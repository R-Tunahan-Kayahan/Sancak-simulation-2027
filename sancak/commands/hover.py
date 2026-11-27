"""Dur: çalışan manevrayı iptal et, kumanda girdisini sıfırla (sürü olduğu yerde asılı kalır)."""
import logging

log = logging.getLogger("sancak.cmd.hover")
NAME, LABEL, SCRIPTED = "hover", "Dur (Hover)", False


def run(swarm):
    swarm.abort.set()
    swarm.set_inputs(0, 0, 0, 0)
    log.info("DUR: manevra iptal, sürü hover")
