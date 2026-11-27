"""Komut dosyaları için ortak yardımcılar."""
import time


class Aborted(Exception):
    """Kullanıcı 'hover' (dur) dedi."""


def animate(swarm, field, target, rate, dt=0.05):
    """SwarmState.<field> değerini `rate` (birim/s) hızla hedefe götürür."""
    while True:
        if swarm.abort.is_set():
            raise Aborted()
        cur = getattr(swarm.snapshot(), field)
        diff = target - cur
        step = rate * dt
        if abs(diff) <= step:
            swarm.update(**{field: target})
            return
        swarm.update(**{field: cur + (step if diff > 0 else -step)})
        time.sleep(dt)


def hold(swarm, seconds, dt=0.05):
    t0 = time.time()
    while time.time() - t0 < seconds:
        if swarm.abort.is_set():
            raise Aborted()
        time.sleep(dt)
