"""Donanımsız mantık testi:  python3 -m tests.test_logic"""
import math
import time

from sancak import config, geo, commands
from sancak.formations import FORMATIONS
from sancak.swarm import Swarm


class FakeDrone:
    """goto() hedefine 5 m/s ile giden sahte İHA."""
    def __init__(self, i):
        self.id, self.name = i, f"fake{i}"
        self.p = [config.SPAWN_NE[i][0], config.SPAWN_NE[i][1], 10.0]
        self.last = None
        self.armed = True
        self.mode = "GUIDED"

    def pos(self):
        return tuple(self.p)

    def goto(self, n, e, a, yaw):
        self.last = (n, e, a, yaw)
        v = [n - self.p[0], e - self.p[1], a - self.p[2]]
        d = math.sqrt(sum(x * x for x in v))
        k = 1 if d < 0.5 else 0.5 / d
        self.p = [self.p[j] + v[j] * k for j in range(3)]

    def set_mode(self, m): self.mode = m
    def wait_disarm(self): return True


def test_formations():
    for name, f in FORMATIONS.items():
        for n in (1, 2, 3, 4, 5, 8):
            o = f.offsets(n, 7.0)
            assert len(o) == n
            assert abs(sum(p[0] for p in o)) < 1e-9 and abs(sum(p[1] for p in o)) < 1e-9
    # çift sayıda komşu mesafesi d olmalı (V/ok başı)
    o = FORMATIONS["v"].raw_offsets(3, 7.0)
    assert abs(math.dist(o[0], o[1]) - 7.0) < 1e-6
    print("formasyonlar OK")


def test_geo():
    n, e = geo.latlon_to_ned(*geo.ned_to_latlon(12.3, -45.6))
    assert abs(n - 12.3) < 1e-3 and abs(e + 45.6) < 1e-3
    x, y = geo.ned_to_body(*geo.body_to_ned(3, 4, 1.1), 1.1)
    assert abs(x - 3) < 1e-9 and abs(y - 4) < 1e-9
    print("geo OK")


def test_swarm():
    drones = [FakeDrone(i) for i in range(3)]
    sw = Swarm(drones)
    sw.start()
    sw.update(cn=0, ce=0, alt=10, flying=True, formation="v")
    time.sleep(6)
    ps = [d.pos() for d in drones]
    exp = FORMATIONS["v"].offsets(3, config.FORMATION_SPACING)
    for d, (dx, dy) in zip(drones, exp):
        assert abs(d.p[0] - dx) < 1.0 and abs(d.p[1] - dy) < 1.0, (d.p, dx, dy)
    print("V formasyonuna oturdu", [tuple(round(x, 1) for x in p) for p in ps])

    # MOVE: ileri tuşu merkezi kuzeye taşır
    sw.set_inputs(fwd=1)
    time.sleep(2)
    sw.set_inputs()
    assert sw.snapshot().cn > 4.0
    # formasyon komutu dispatch üzerinden (klavye/GUI/joystick yolu)
    commands.dispatch(sw, "formation", name="arrow")
    assert sw.snapshot().formation == "arrow"
    commands.dispatch(sw, "formation", name="line")
    assert sw.snapshot().formation == "line"
    # yaw tek tuş
    commands.dispatch(sw, "yaw")
    time.sleep(1)
    assert sw.job_lock.locked()
    commands.dispatch(sw, "hover")
    time.sleep(0.5)
    assert not sw.job_lock.locked()
    # MANEUVER modunda merkez sabit, pitch eğilir
    commands.dispatch(sw, "mode")
    c0 = sw.snapshot().cn
    sw.set_inputs(fwd=1)
    time.sleep(2)
    s = sw.snapshot()
    assert abs(s.cn - c0) < 1e-6 and s.pitch > 0.3, (s.cn, c0, s.pitch)
    print("hareket / manevra / abort OK, pitch=%.0f°" % (s.pitch / config.DEG))
    sw.stop()


if __name__ == "__main__":
    test_formations(); test_geo(); test_swarm()
    print("TÜM TESTLER GEÇTİ")
