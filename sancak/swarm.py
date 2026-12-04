"""Sürü referans durumu + tek-kumanda girdisinden sürü hareketi.

SwarmState, /swarm/leader_state benzeri ortak mesajdır. `Swarm` 20 Hz'de bu
durumu kumanda girdisine göre ilerletir; her İHA'nın DroneAgent'ı bunu okuyup
kendi hedefini hesaplar.

Modlar (şartname 3.5):
  MOVE     Sürü Hareket Modu : YALNIZCA hareket — formasyon korunarak ileri/geri, sağ/sol,
                               yukarı/aşağı, yön (yaw). Pitch/roll/yaw manevraları yapılamaz.
  MANEUVER Manevra Modu      : YALNIZCA manevra — merkez ve irtifa SABİT; formasyon toplu eğilir
                               (pitch/roll) / döner (yaw). İleri/geri, sağ/sol, yüksel/alçal yok.
"""
import logging
import math
import threading
import time
from dataclasses import dataclass, field, replace

from . import assign, config, geo
from .agent import DroneAgent
from .formations import get_formation

log = logging.getLogger("sancak.swarm")


@dataclass
class SwarmState:
    cn: float = 0.0                 # merkez kuzey (m)
    ce: float = 0.0                 # merkez doğu (m)
    alt: float = 0.0                # merkez irtifa (m)
    yaw: float = 0.0                # formasyon yönü (rad, kuzeyden saat yönü)
    roll: float = 0.0               # formasyon roll (rad)
    pitch: float = 0.0              # formasyon pitch (rad)
    formation: str = config.DEFAULT_FORMATION
    spacing: float = config.FORMATION_SPACING
    mode: str = "MOVE"
    flying: bool = False
    active: tuple = ()
    slots: tuple = ()               # slots[k]: active[k] İHA'sının formasyondaki slot indeksi (dinamik atama)


@dataclass
class Inputs:
    fwd: float = 0.0
    right: float = 0.0
    up: float = 0.0
    yaw: float = 0.0


def _approach(cur, target, max_step):
    d = target - cur
    return target if abs(d) <= max_step else cur + math.copysign(max_step, d)


class Swarm:
    def __init__(self, drones):
        self.drones = drones
        self._lock = threading.RLock()
        self._state = SwarmState(active=tuple(d.id for d in drones))
        self.inputs = Inputs()
        self.scripted = False                   # komut dosyası çalışırken kumanda yok sayılır
        self.job_lock = threading.Lock()
        self.abort = threading.Event()
        self.agents = []
        self._running = False
        self.home = None                        # kalkış anındaki durum (iniş/RTL buraya döner)

    def require_mode(self, mode, what):
        """Komut yalnızca belirtilen modda çalışır; değilse uyarır ve False döner."""
        if self.snapshot().mode == mode:
            return True
        name = "Manevra Modunda" if mode == "MANEUVER" else "Sürü Hareket Modunda"
        log.warning("%s yalnızca %s yapılabilir. Mod değiştirmek için M'ye basın.", what, name)
        return False

    # ---------------------------------------------------------- durum erişimi
    def snapshot(self) -> SwarmState:
        with self._lock:
            return replace(self._state)

    def update(self, **kw):
        with self._lock:
            for k, v in kw.items():
                setattr(self._state, k, v)

    # ---------------------------------------------------------- dinamik slot atama
    def assign_slots(self, formation=None, announce=True):
        """Formasyon slotlarını İHA'lara, anlık konuma göre toplam yol en kısa olacak şekilde dağıtır.

        Sabit sıra (drone1 -> slot 1 ...) yerine her İHA'ya en yakın boş slot düşer; böylece
        formasyon geçişinde İHA'lar birbirinin yolunu kesmez / gereksiz uzağa gitmez.
        """
        s = self.snapshot()
        name = formation or s.formation
        n = len(s.active)
        if n == 0:
            return
        by_id = {d.id: d for d in self.drones}
        cur = []
        for did in s.active:
            px, py, _ = by_id[did].pos()
            cur.append(geo.ned_to_body(px - s.cn, py - s.ce, s.yaw))
        fm = get_formation(name)
        targets = fm.offsets(n, s.spacing)
        prev = list(s.slots) if len(s.slots) == n else None
        res = assign.assign_slots(cur, targets, prev)
        self.update(slots=tuple(res))
        if announce:
            fixed = list(range(n))
            d_new = assign.total_distance(cur, targets, res)
            d_old = assign.total_distance(cur, targets, fixed)
            parts = ", ".join(f"{by_id[did].name}->slot {res[k] + 1}" for k, did in enumerate(s.active))
            log.info("Formasyon %s atama: %s  (toplam yol %.1f m; sabit sıra olsaydı %.1f m)",
                     fm.label, parts, d_new, d_old)
            for k, did in enumerate(s.active):
                by_id[did].event(f"{fm.label} formasyonu: slot {res[k] + 1}/{n}'e geçiyor", "cmd")

    def set_formation(self, name):
        """Formasyonu değiştirir; havadaysa slotları dinamik olarak yeniden dağıtır."""
        s = self.snapshot()
        if s.flying:
            self.assign_slots(name)     # önce atama, sonra formasyon: ajan tutarsız slot görmesin
        self.update(formation=name)

    def set_inputs(self, fwd=0.0, right=0.0, up=0.0, yaw=0.0):
        c = lambda v: max(-1.0, min(1.0, v))
        with self._lock:
            self.inputs = Inputs(c(fwd), c(right), c(up), c(yaw))

    # ---------------------------------------------------------- yaşam döngüsü
    def start(self):
        self._running = True
        self.agents = [DroneAgent(d, self) for d in self.drones]
        for a in self.agents:
            a.start()
        threading.Thread(target=self._control_loop, daemon=True, name="swarm-control").start()
        log.info("Sürü başlatıldı: %d İHA", len(self.drones))

    def stop(self):
        self._running = False
        for a in self.agents:
            a.stop()

    # ---------------------------------------------------------- kumanda döngüsü
    def _control_loop(self):
        dt = 1.0 / config.CONTROL_HZ
        tilt_step = config.TILT_RATE_DEG * config.DEG * dt
        max_tilt = config.MAX_TILT_DEG * config.DEG
        while self._running:
            with self._lock:
                s, i = self._state, self.inputs
                if s.flying and not self.scripted:
                    s.yaw += i.yaw * config.YAW_RATE_DEG * config.DEG * dt
                    if s.mode == "MOVE":
                        s.alt = min(max(s.alt + i.up * config.CLIMB_SPEED * dt,
                                        config.ALT_MIN), config.ALT_MAX)
                        v = config.MOVE_SPEED * dt
                        s.cn += (i.fwd * math.cos(s.yaw) - i.right * math.sin(s.yaw)) * v
                        s.ce += (i.fwd * math.sin(s.yaw) + i.right * math.cos(s.yaw)) * v
                        s.pitch = _approach(s.pitch, 0.0, tilt_step)
                        s.roll = _approach(s.roll, 0.0, tilt_step)
                    else:  # MANEUVER: merkez ve irtifa sabit, formasyon eğilir
                        s.pitch = _approach(s.pitch, i.fwd * max_tilt, tilt_step)
                        s.roll = _approach(s.roll, i.right * max_tilt, tilt_step)
            time.sleep(dt)
