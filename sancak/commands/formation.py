"""Formasyon değiştirme (Çizgi / V / Ok Başı).

Slotlar sabit değildir: swarm.set_formation() her İHA'yı anlık konumuna göre en uygun (toplam yolu
en kısa) slota dinamik olarak atar. Slot yumuşatması ajanlarda yapılır."""
import logging

from ..formations import FORMATIONS

log = logging.getLogger("sancak.cmd.formation")
NAME, LABEL, SCRIPTED = "formation", "Formasyon", False


def run(swarm, name="line"):
    if name not in FORMATIONS:
        log.error("Bilinmeyen formasyon: %s", name)
        return
    swarm.set_formation(name)
    log.info("Formasyon -> %s", FORMATIONS[name].label)
