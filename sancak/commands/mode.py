"""Sürü Hareket Modu <-> Manevra Modu geçişi."""
import logging

log = logging.getLogger("sancak.cmd.mode")
NAME, LABEL, SCRIPTED = "mode", "Mod değiştir", False


def run(swarm):
    new = "MANEUVER" if swarm.snapshot().mode == "MOVE" else "MOVE"
    swarm.update(mode=new)
    log.info("Mod -> %s", "Manevra Modu (merkez sabit)" if new == "MANEUVER" else "Sürü Hareket Modu")
