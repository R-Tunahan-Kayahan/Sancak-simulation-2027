"""Donanımsız mantık testi:  python3 -m tests.test_logic"""
import itertools
import math
import random
import time

from sancak import assign, config, geo, commands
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
        self.evs = []

    def pos(self):
        return tuple(self.p)

    def goto(self, n, e, a, yaw):
        self.last = (n, e, a, yaw)
        v = [n - self.p[0], e - self.p[1], a - self.p[2]]
        d = math.sqrt(sum(x * x for x in v))
        k = 1 if d < 0.5 else 0.5 / d
        self.p = [self.p[j] + v[j] * k for j in range(3)]

    def event(self, text, tag="info"): self.evs.append((text, tag))
    def set_mode(self, m): self.mode = m
    def wait_disarm(self, timeout=60): return True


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


def test_assignment():
    """Macar algoritması brute-force ile aynı toplam yolu vermeli."""
    rnd = random.Random(1)
    for _ in range(300):
        n = rnd.randint(1, 6)
        pts = [(rnd.uniform(-20, 20), rnd.uniform(-20, 20)) for _ in range(n)]
        slt = [(rnd.uniform(-20, 20), rnd.uniform(-20, 20)) for _ in range(n)]
        res = assign.assign_slots(pts, slt)
        assert sorted(res) == list(range(n))
        best = min(assign.total_distance(pts, slt, p) for p in itertools.permutations(range(n)))
        assert abs(assign.total_distance(pts, slt, res) - best) < 1e-6
    # çizgi -> V: ortadaki İHA lider (en öndeki) slota en yakın olduğu için oraya geçmeli
    d = config.FORMATION_SPACING
    line = FORMATIONS["line"].offsets(3, d)
    v = FORMATIONS["v"].offsets(3, d)
    res = assign.assign_slots(line, v)
    assert res[1] == 0, res            # drone2 (orta) -> V'nin ucu (slot 0)
    assert assign.total_distance(line, v, res) < assign.total_distance(line, v, [0, 1, 2])
    # eşit maliyette önceki atama korunur (aynı formasyona tekrar basınca yer değiştirme yok)
    assert assign.assign_slots(line, line, prev=[0, 1, 2]) == [0, 1, 2]
    print("dinamik atama OK (V geçişi:", res, ")")


def test_swarm():
    drones = [FakeDrone(i) for i in range(3)]
    sw = Swarm(drones)
    sw.start()
    # takeoff komutunun yaptığı gibi: önce atama, sonra flying
    sw.update(cn=0, ce=0, alt=10, flying=False, formation="v", slots=())
    sw.assign_slots()
    sw.update(flying=True)
    time.sleep(6)
    ps = [d.pos() for d in drones]
    exp = FORMATIONS["v"].offsets(3, config.FORMATION_SPACING)
    slots = sw.snapshot().slots          # dinamik atama: drone i -> slots[i]
    for d, k in zip(drones, slots):
        dx, dy = exp[k]
        assert abs(d.p[0] - dx) < 1.0 and abs(d.p[1] - dy) < 1.0, (d.p, dx, dy)
    print("V formasyonuna oturdu", [tuple(round(x, 1) for x in p) for p in ps])

    s0 = sw.snapshot()
    assert sorted(s0.slots) == [0, 1, 2], s0.slots
    assert s0.slots[1] == 0, s0.slots   # çizgiden V'ye: orta İHA uç slota
    assert any("oturdu" in t for d in drones for t, _ in d.evs), "slota oturma olayı yok"
    assert any("konum" in t for d in drones for t, _ in d.evs), "konum olayı yok"
    # MOVE: ileri tuşu merkezi kuzeye taşır
    sw.set_inputs(fwd=1)
    time.sleep(2)
    sw.set_inputs()
    assert sw.snapshot().cn > 4.0
    # formasyon komutu dispatch üzerinden (klavye/GUI/joystick yolu)
    commands.dispatch(sw, "formation", name="arrow")
    assert sw.snapshot().formation == "arrow"
    assert sorted(sw.snapshot().slots) == [0, 1, 2]
    # hedef-slot çakışması yok: her İHA'nın aldığı slot farklı olmalı
    assert len(set(sw.snapshot().slots)) == 3
    commands.dispatch(sw, "formation", name="line")
    assert sw.snapshot().formation == "line"
    # MOVE modunda manevra yok: tek tuş yaw/pitch/roll çalışmaz
    for m in ("yaw", "pitch", "roll"):
        commands.dispatch(sw, m)
        time.sleep(0.3)
        assert not sw.job_lock.locked(), m
    # MOVE modunda yüksel çalışır
    a0 = sw.snapshot().alt
    sw.set_inputs(up=1)
    time.sleep(0.5)
    sw.set_inputs()
    assert sw.snapshot().alt > a0
    # MANEUVER modu: yaw tek tuş çalışır, hover iptal eder
    commands.dispatch(sw, "mode")
    commands.dispatch(sw, "yaw")
    time.sleep(1)
    assert sw.job_lock.locked()
    commands.dispatch(sw, "hover")
    time.sleep(0.5)
    assert not sw.job_lock.locked()
    # MANEUVER: merkez ve irtifa sabit (ileri / yüksel girdisi hareket ettirmez), pitch eğilir
    s0 = sw.snapshot()
    sw.set_inputs(fwd=1, right=1, up=1)
    time.sleep(2)
    s = sw.snapshot()
    assert abs(s.cn - s0.cn) < 1e-6 and abs(s.ce - s0.ce) < 1e-6 and abs(s.alt - s0.alt) < 1e-6
    assert s.pitch > 0.3 and s.roll > 0.3, (s.pitch, s.roll)
    sw.set_inputs()
    commands.dispatch(sw, "altitude", alt=20)            # irtifa değişimi = hareket -> çalışmaz
    time.sleep(0.3)
    assert not sw.job_lock.locked() and abs(sw.snapshot().alt - s0.alt) < 1e-6
    print("hareket / manevra ayrımı / abort OK, pitch=%.0f°" % (s.pitch / config.DEG))
    sw.stop()


def test_land_rtl():
    """İniş: başlangıç formasyonu + kalkış noktası, sonra RTL."""
    from sancak.commands import land
    drones = [FakeDrone(i) for i in range(3)]
    sw = Swarm(drones)
    sw.start()
    sw.update(cn=0, ce=0, alt=10, yaw=0, flying=False, formation="line", slots=())
    sw.assign_slots(announce=False)
    s = sw.snapshot()
    sw.home = {"cn": s.cn, "ce": s.ce, "alt": s.alt, "yaw": s.yaw,
               "formation": s.formation, "slots": s.slots, "active": s.active}
    home_slots = s.slots
    sw.update(flying=True)
    sw.set_formation("v")
    sw.update(cn=6.0, ce=-4.0, alt=15.0, yaw=1.0, mode="MANEUVER", pitch=0.2)
    time.sleep(4)
    land.run(sw)
    s = sw.snapshot()
    assert s.formation == "line" and s.slots == home_slots
    assert (s.cn, s.ce, s.alt, s.pitch) == (0, 0, 10, 0) and abs(s.yaw) < 1e-9
    assert not s.flying and all(d.mode == "RTL" for d in drones)
    offs = FORMATIONS["line"].offsets(3, config.FORMATION_SPACING)
    for d, k in zip(drones, home_slots):
        assert math.dist(d.p, (offs[k][0], offs[k][1], 10.0)) < 1.5, (d.p, offs[k])
    print("iniş: başlangıç formasyonu + kalkış noktası + RTL OK")
    sw.stop()


def test_model_builder():
    """Model üretici: Iris mesh'leri kalır; bacak, kamera ve pervane rengi değişir."""
    import xml.etree.ElementTree as ET
    from sancak.sim import model_builder as mb
    rotors = "".join(
        f'<link name="rotor_{i}"><pose>{x} {y} 0.023 0 0 0</pose><visual name="rotor_{i}_visual"><geometry>'
        f'<mesh><uri>model://iris_with_standoffs/meshes/iris_prop.dae</uri></mesh></geometry>'
        f'<material><diffuse>0 0 1 1</diffuse></material></visual></link>'
        for i, (x, y) in enumerate([(0.13, -0.22), (-0.13, 0.2), (0.13, 0.22), (-0.13, -0.2)]))
    frame = ('<sdf version="1.9"><model name="iris_with_standoffs"><pose>0 0 0.19 0 0 0</pose>'
             '<link name="base_link"><visual name="base_link_inertia_visual"><geometry><mesh>'
             '<uri>model://iris_with_standoffs/meshes/iris.dae</uri></mesh></geometry></visual>'
             '<visual name="front_left_leg_visual"><geometry><cylinder><radius>0.005</radius>'
             '<length>0.17</length></cylinder></geometry></visual><collision name="c"/></link>'
             '<link name="imu_link"><sensor name="imu_sensor" type="imu"/></link>' + rotors + '</model></sdf>')
    ap = ('<sdf version="1.9"><model name="iris_with_ardupilot"><include><uri>model://iris_with_standoffs</uri>'
          '</include><plugin name="ArduPilotPlugin" filename="ArduPilotPlugin"><fdm_port_in>9002</fdm_port_in>'
          '</plugin></model></sdf>')
    root = ET.fromstring(mb.build_model_sdf(ap, frame, 9012, "drone2/camera").split("-->", 1)[1])
    inner = root.find("model/model")
    base = inner.find("link[@name='base_link']")
    assert inner.get("name") == "iris_with_standoffs" and root.find("model/include") is None
    assert root.findtext(".//fdm_port_in") == "9012"
    assert root.find(".//sensor[@name='imu_sensor']") is not None
    assert root.findtext(".//sensor[@type='camera']/topic") == "drone2/camera"
    assert base.find("visual[@name='base_link_inertia_visual']/geometry/mesh") is not None   # gövde aynı
    assert base.find("visual[@name='front_left_leg_visual']") is None                         # eski bacak yok
    assert base.find("visual[@name='sancak_skid_left']") is not None                          # yeni bacak var
    for i, front in ((0, True), (1, False), (2, True), (3, False)):
        vis = inner.find(f"link[@name='rotor_{i}']/visual[@name='rotor_{i}_visual']")
        assert vis.find("geometry/mesh") is not None                                          # pervane şekli aynı
        rgb = vis.findtext("material/diffuse").split()[:3]
        assert (rgb[0] == "1") == front, (i, rgb)     # ön: turuncu, arka: siyah

if __name__ == "__main__":
    test_formations(); test_geo(); test_assignment(); test_swarm(); test_land_rtl(); test_model_builder()
    print("TÜM TESTLER GEÇTİ")
