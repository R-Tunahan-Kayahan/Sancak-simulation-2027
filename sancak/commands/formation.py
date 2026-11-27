"""Formasyon değiştirme (Çizgi / V / Ok Başı). Slot yumuşatması ajanlarda yapılır."""
import logging

from ..formations import FORMATIONS

log = logging.getLogger("sancak.cmd.formation")
NAME, LABEL, SCRIPTED = "formation", "Formasyon", False


def run(swarm, name="line"):
    if name not in FORMATIONS:
        log.error("Bilinmeyen formasyon: %s", name)
        return
    swarm.update(formation=name)
    log.info("Formasyon -> %s", FORMATIONS[name].label)
