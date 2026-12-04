"""İniş = RTL (Return To Launch / eve dönüş).

1. Eğim sıfırlanır (pitch/roll = 0).
2. Sürü, kalkıştaki BAŞLANGIÇ FORMASYONUNA döner: aynı formasyon tipi, her İHA kalkışta aldığı
   slota, aynı yön (yaw) ve kalkış irtifası.
3. Sürü formasyon korunarak kalkış noktasının (başlangıç merkezi) üzerine uçar.
4. Her İHA'ya ArduPilot RTL modu verilir: kendi kalkış (home) noktasına döner ve oraya iner.
   (params/sancak_swarm.parm: RTL_ALT 100 -> mevcut irtifada döner, önce tırmanmaz.)
"""
import logging
import math
import time

from .. import config, geo
from ..formations import get_formation
from ._util import Aborted, animate, animate_center

log = logging.getLogger("sancak.cmd.land")
NAME, LABEL, SCRIPTED = "land", "İniş (RTL)", True

RETURN_TIMEOUT = 60.0       # s - başlangıç formasyonuna oturma için en fazla bekleme
RTL_DISARM_TIMEOUT = 180.0  # s - RTL ile inip disarm olma için en fazla bekleme


def _wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def _wait_formation(swarm, timeout):
    """Her İHA başlangıç slotuna yeterince yaklaşana kadar bekler."""
    t0 = time.time()
    by_id = {d.id: d for d in swarm.drones}
    while time.time() - t0 < timeout:
        if swarm.abort.is_set():
            raise Aborted()
        s = swarm.snapshot()
        offs = get_formation(s.formation).offsets(len(s.active), s.spacing)
        worst = 0.0
        for k, did in enumerate(s.active):
            dx, dy = offs[s.slots[k]]
            dn, de = geo.body_to_ned(dx, dy, s.yaw)
            p = by_id[did].pos()
            worst = max(worst, math.dist(p, (s.cn + dn, s.ce + de, s.alt)))
        if worst < config.SETTLE_DIST * 1.5:
            return True
        time.sleep(0.2)
    return False


def run(swarm):
    st = swarm.snapshot()
    if not st.flying:
        log.warning("Sürü havada değil")
        return
    home = swarm.home
    log.info("İniş (RTL): sürü başlangıç formasyonuna ve kalkış noktasına dönüyor")
    animate(swarm, "pitch", 0.0, config.TILT_RATE_DEG * config.DEG)
    animate(swarm, "roll", 0.0, config.TILT_RATE_DEG * config.DEG)

    if home and tuple(home["active"]) == tuple(st.active):
        # başlangıç formasyonu + her İHA kalkıştaki slotuna
        swarm.update(formation=home["formation"], slots=tuple(home["slots"]))
        log.info("Başlangıç formasyonu: %s", get_formation(home["formation"]).label)
        cur = swarm.snapshot().yaw
        animate(swarm, "yaw", cur + _wrap(home["yaw"] - cur), config.YAW_RATE_DEG * config.DEG)
        animate(swarm, "alt", home["alt"], config.CLIMB_SPEED)
        animate_center(swarm, home["cn"], home["ce"], config.MOVE_SPEED)
        log.info("Kalkış noktasının üzerinde; İHA'ların formasyona oturması bekleniyor...")
        if not _wait_formation(swarm, RETURN_TIMEOUT):
            log.warning("Başlangıç formasyonuna tam oturulamadı, yine de RTL veriliyor")
    else:
        log.warning("Kalkış bilgisi yok; doğrudan RTL veriliyor")

    swarm.update(flying=False)
    for d in swarm.drones:
        d.set_mode("RTL")
    log.info("RTL modu verildi: her İHA kendi kalkış noktasına dönüp iniyor, disarm bekleniyor...")
    ok = all(d.wait_disarm(RTL_DISARM_TIMEOUT) for d in swarm.drones)
    log.info("Tüm İHA'lar disarm oldu." if ok else "Disarm zaman aşımı!")
