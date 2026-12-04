"""Tek tuş YAW manevrası: merkez sabit, formasyon merkez etrafında 360° döner."""
import logging
import math

from .. import config
from ._util import animate

log = logging.getLogger("sancak.cmd.yaw")
NAME, LABEL, SCRIPTED = "yaw", "Yaw manevrası", True


def run(swarm):
    st = swarm.snapshot()
    if not st.flying:
        log.warning("Önce kalkış yapın")
        return
    if not swarm.require_mode("MANEUVER", "Yaw manevrası"):
        return
    log.info("YAW manevrası: formasyon 360° dönüyor")
    animate(swarm, "yaw", st.yaw + 2 * math.pi, config.MANEUVER_YAW_RATE_DEG * config.DEG)
    log.info("YAW manevrası bitti")
