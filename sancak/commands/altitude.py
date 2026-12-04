"""İrtifa değişimi: formasyon korunarak Z ekseninde hedef irtifaya geçiş."""
import logging

from .. import config
from ._util import animate

log = logging.getLogger("sancak.cmd.altitude")
NAME, LABEL, SCRIPTED = "altitude", "İrtifa", True


def run(swarm, alt=15.0):
    if not swarm.snapshot().flying:
        log.warning("Önce kalkış yapın")
        return
    if not swarm.require_mode("MOVE", "İrtifa değişimi"):
        return
    alt = min(max(float(alt), config.ALT_MIN), config.ALT_MAX)
    log.info("İrtifa değişimi -> %.1f m", alt)
    animate(swarm, "alt", alt, config.CLIMB_SPEED * 1.5)
    log.info("İrtifa tamam: %.1f m", alt)
