"""Her İHA için bağımsız hedef hesabı (dağıtık yaklaşım).

Swarm referansı (merkez, yaw, formasyon tipi, eğim) tek bir mesaj gibi yayınlanır;
her İHA kendi slotunu, kendi APF itmesini ve kendi setpoint'ini KENDİ iş parçacığında
hesaplar. Lider/merkez bir İHA'ya bağımlı komut üretimi yoktur.
"""
import logging
import math
import threading
import time

from . import apf, config, geo
from .formations import get_formation

log = logging.getLogger("sancak.agent")


class DroneAgent(threading.Thread):
    def __init__(self, drone, swarm):
        super().__init__(daemon=True, name=f"agent-{drone.name}")
        self.drone = drone
        self.swarm = swarm
        self.cur_off = None            # gövde çerçevesinde anlık slot ofseti (x, y, z)
        self.slot = None               # dinamik atanmış formasyon slotu (0 tabanlı)
        self._t = time.monotonic()
        self._run = True
        self._key = None               # (formasyon, slot): değişince "slota oturdu" bildirimi beklenir
        self._pending_settle = False
        self._last_log = 0.0
        self._last_pos = None

    def stop(self):
        self._run = False

    def run(self):
        dt = 1.0 / config.AGENT_HZ
        while self._run:
            st = self.swarm.snapshot()
            if st.flying and self.drone.id in st.active:
                try:
                    self._step(st)
                except Exception:
                    log.exception("%s adım hatası", self.drone.name)
            else:
                if self.cur_off is not None:
                    self._key, self._pending_settle, self._last_pos = None, False, None
                self.cur_off = None
                self.slot = None
            time.sleep(dt)

    # -------------------------------------------------------------
    def desired_offset(self, st):
        """Formasyon slotu + pitch/roll eğimi (Z katkısı, KTR 5.4)."""
        idx = st.active.index(self.drone.id)
        # slot sabit sıra değil: Swarm.assign_slots() en yakın slotu dinamik atar
        slot = st.slots[idx] if len(st.slots) == len(st.active) else idx
        self.slot = slot
        dx, dy = get_formation(st.formation).offsets(len(st.active), st.spacing)[slot]
        dz = -dy * math.sin(st.roll) + dx * math.sin(st.pitch)
        return dx * math.cos(st.pitch), dy * math.cos(st.roll), dz

    def _step(self, st):
        now = time.monotonic()
        dt, self._t = now - self._t, now
        px, py, pz = self.drone.pos()

        want = self.desired_offset(st)
        if self.cur_off is None:       # ilk adım: gerçek konumdan başla (ani sıçrama yok)
            bx, by = geo.ned_to_body(px - st.cn, py - st.ce, st.yaw)
            self.cur_off = (bx, by, pz - st.alt)
        step = config.OFFSET_EASE_SPEED * min(dt, 0.5)
        vec = [w - c for w, c in zip(want, self.cur_off)]
        dist = math.sqrt(sum(v * v for v in vec))
        k = 1.0 if dist <= step or dist < 1e-6 else step / dist
        self.cur_off = tuple(c + v * k for c, v in zip(self.cur_off, vec))

        dn, de = geo.body_to_ned(self.cur_off[0], self.cur_off[1], st.yaw)
        tn, te = st.cn + dn, st.ce + de
        ta = min(max(st.alt + self.cur_off[2], 2.0), config.ALT_MAX)

        others = [d.pos() for d in self.swarm.drones
                  if d.id != self.drone.id and d.id in st.active]
        fn, fe, fa = apf.repulsion((px, py, pz), others)
        self.drone.goto(tn + fn, te + fe, ta + fa, st.yaw)
        self._report(st, now, (px, py, pz), (tn, te, ta))

    def _report(self, st, now, pos, target):
        """İHA'nın kendi paneline: slota oturma + periyodik konum/hız bilgisi."""
        n = len(st.active)
        key = (st.formation, self.slot)
        if key != self._key:
            self._key, self._pending_settle = key, True
        err = math.dist(pos, target)
        if self._pending_settle and err < config.SETTLE_DIST:
            self._pending_settle = False
            self.drone.event(f"slot {self.slot + 1}/{n}'e oturdu ({get_formation(st.formation).label})", "ok")
        if now - self._last_log >= config.POS_LOG_S:
            v = 0.0
            if self._last_pos is not None:
                v = math.dist(pos[:2], self._last_pos[:2]) / max(now - self._last_log, 1e-3)
            self._last_log, self._last_pos = now, pos
            self.drone.event(
                f"konum N {pos[0]:6.1f} E {pos[1]:6.1f} irt {pos[2]:4.1f} m | hız {v:3.1f} m/s | "
                f"hedefe {err:4.1f} m | slot {self.slot + 1}", "pos")
