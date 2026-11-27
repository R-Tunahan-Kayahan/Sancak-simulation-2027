"""Komut kayıt defteri. GUI, klavye ve joystick hepsi `dispatch` kullanır.

Yeni komut eklemek: bu klasöre NAME/LABEL/SCRIPTED/run(swarm, **kw) içeren dosya koy,
aşağıdaki listeye ekle.
"""
import logging
import threading

from . import takeoff, land, formation, altitude, pitch, roll, yaw, mode, hover
from ._util import Aborted

log = logging.getLogger("sancak.cmd")

COMMANDS = {m.NAME: m for m in (takeoff, land, formation, altitude, pitch, roll, yaw, mode, hover)}


def dispatch(swarm, command, /, **kw):
    """command: komut adı (positional-only; kw içinde 'name' gibi parametreler çakışmasın)."""
    cmd = COMMANDS.get(command)
    if cmd is None:
        log.warning("Bilinmeyen komut: %s", command)
        return
    if swarm is None:
        log.warning("Sürü hazır değil. Önce 'Başlat'a basın.")
        return
    if not cmd.SCRIPTED:
        cmd.run(swarm, **kw)
        return
    if not swarm.job_lock.acquire(blocking=False):
        log.warning("Başka bir komut çalışıyor (%s). 'Dur' ile iptal edebilirsiniz.", cmd.LABEL)
        return
    swarm.abort.clear()

    def job():
        swarm.scripted = True
        try:
            cmd.run(swarm, **kw)
        except Aborted:
            log.info("%s iptal edildi", cmd.LABEL)
        except Exception:
            log.exception("%s hata verdi", cmd.LABEL)
        finally:
            swarm.scripted = False
            swarm.job_lock.release()

    threading.Thread(target=job, daemon=True, name=f"cmd-{command}").start()
