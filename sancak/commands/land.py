"""Formasyon korunarak alçalıp iniş (LAND)."""
import logging

from .. import config
from ._util import animate

log = logging.getLogger("sancak.cmd.land")
NAME, LABEL, SCRIPTED = "land", "İniş", True


def run(swarm):
    if not swarm.snapshot().flying:
        log.warning("Sürü havada değil")
        return
    log.info("İniş: eğim sıfırlanıyor, formasyon korunarak alçalınıyor")
    animate(swarm, "pitch", 0.0, config.TILT_RATE_DEG * config.DEG)
    animate(swarm, "roll", 0.0, config.TILT_RATE_DEG * config.DEG)
    animate(swarm, "alt", config.LAND_ALT, config.CLIMB_SPEED)
    swarm.update(flying=False)
    for d in swarm.drones:
        d.set_mode("LAND")
    log.info("LAND modu verildi, disarm bekleniyor...")
    ok = all(d.wait_disarm() for d in swarm.drones)
    log.info("Tüm İHA'lar disarm oldu." if ok else "Disarm zaman aşımı!")
