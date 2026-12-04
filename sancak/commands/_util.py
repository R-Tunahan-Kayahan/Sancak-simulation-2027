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


def animate_center(swarm, cn, ce, speed, dt=0.05):
    """Sürü merkezini (cn, ce) noktasına `speed` m/s ile düz çizgide götürür."""
    while True:
        if swarm.abort.is_set():
            raise Aborted()
        s = swarm.snapshot()
        dn, de = cn - s.cn, ce - s.ce
        d = (dn * dn + de * de) ** 0.5
        step = speed * dt
        if d <= step:
            swarm.update(cn=cn, ce=ce)
            return
        swarm.update(cn=s.cn + dn / d * step, ce=s.ce + de / d * step)
        time.sleep(dt)


def hold(swarm, seconds, dt=0.05):
    t0 = time.time()
    while time.time() - t0 < seconds:
        if swarm.abort.is_set():
            raise Aborted()
        time.sleep(dt)
