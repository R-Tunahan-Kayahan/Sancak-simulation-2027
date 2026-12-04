"""Tek tuş PITCH manevrası: merkez sabit, formasyon toplu yukarı/aşağı eğilir."""
import logging

from .. import config
from ._util import animate, hold

log = logging.getLogger("sancak.cmd.pitch")
NAME, LABEL, SCRIPTED = "pitch", "Pitch manevrası", True


def run(swarm):
    if not swarm.snapshot().flying:
        log.warning("Önce kalkış yapın")
        return
    if not swarm.require_mode("MANEUVER", "Pitch manevrası"):
        return
    a, r = config.MAX_TILT_DEG * config.DEG, config.TILT_RATE_DEG * config.DEG
    log.info("PITCH manevrası: +%.0f° / -%.0f°", config.MAX_TILT_DEG, config.MAX_TILT_DEG)
    for target in (a, -a, 0.0):
        animate(swarm, "pitch", target, r)
        hold(swarm, 1.0)
    log.info("PITCH manevrası bitti")
