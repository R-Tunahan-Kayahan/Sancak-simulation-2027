"""Tek tuş ROLL manevrası: merkez sabit, formasyon toplu sağa/sola eğilir."""
import logging

from .. import config
from ._util import animate, hold

log = logging.getLogger("sancak.cmd.roll")
NAME, LABEL, SCRIPTED = "roll", "Roll manevrası", True


def run(swarm):
    if not swarm.snapshot().flying:
        log.warning("Önce kalkış yapın")
        return
    if not swarm.require_mode("MANEUVER", "Roll manevrası"):
        return
    a, r = config.MAX_TILT_DEG * config.DEG, config.TILT_RATE_DEG * config.DEG
    log.info("ROLL manevrası: +%.0f° / -%.0f°", config.MAX_TILT_DEG, config.MAX_TILT_DEG)
    for target in (a, -a, 0.0):
        animate(swarm, "roll", target, r)
        hold(swarm, 1.0)
    log.info("ROLL manevrası bitti")
