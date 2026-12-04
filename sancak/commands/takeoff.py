"""Tek komutla eş zamanlı otonom kalkış."""
import logging
import threading

from .. import config

log = logging.getLogger("sancak.cmd.takeoff")
NAME, LABEL, SCRIPTED = "takeoff", "Kalkış", True


def _parallel(drones, fn):
    res = [None] * len(drones)

    def work(k, d):
        res[k] = fn(d)

    ts = [threading.Thread(target=work, args=(k, d)) for k, d in enumerate(drones)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    return res


def run(swarm, alt=config.TAKEOFF_ALT):
    if swarm.snapshot().flying:
        log.warning("Sürü zaten havada")
        return
    drones = swarm.drones
    log.info("GUIDED moduna geçiliyor...")
    _parallel(drones, lambda d: d.set_mode("GUIDED"))
    log.info("Tüm İHA'lar ARM ediliyor (GPS/EKF hazır olana kadar denenir)...")
    if not all(_parallel(drones, lambda d: d.arm())):
        log.error("ARM başarısız. SITL konsol loguna bakın (logs/sitl*.log)")
        return
    log.info("Eş zamanlı kalkış -> %.0f m", alt)
    _parallel(drones, lambda d: d.takeoff(alt))
    if not all(_parallel(drones, lambda d: d.wait_altitude(alt))):
        log.error("Kalkış irtifasına ulaşılamadı")
        return
    pos = [d.pos() for d in drones]
    swarm.update(cn=sum(p[0] for p in pos) / len(pos), ce=sum(p[1] for p in pos) / len(pos),
                 alt=alt, yaw=0.0, roll=0.0, pitch=0.0, flying=False,
                 active=tuple(d.id for d in drones), slots=())
    swarm.assign_slots()                # her İHA kalkış konumuna en yakın slota
    s = swarm.snapshot()
    swarm.home = {"cn": s.cn, "ce": s.ce, "alt": s.alt, "yaw": s.yaw,
                  "formation": s.formation, "slots": s.slots, "active": s.active}
    swarm.update(flying=True)
    log.info("Kalkış tamam. Sürü formasyona giriyor: %s", swarm.snapshot().formation)
