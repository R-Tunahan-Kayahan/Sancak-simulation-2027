"""SANCAK İHA modellerini (models/iris_1..N) üretir.

Temel model ardupilot_gazebo'daki orijinal Iris'tir ve AYNEN korunur:
  - iris_with_ardupilot   -> ArduPilot eklentisi, LiftDrag, motor ayarları
  - iris_with_standoffs   -> gövde mesh'i (iris.dae), pervane mesh'leri, kütle, atalet,
                             çarpışma, IMU, rotor eklemleri
Yalnızca üç şey değişir:
  1. Bacaklar: orijinal ince dikme bacakların GÖRSELİ kaldırılır; yerine yana açılan
     4 karbon bacak + köpük kaplı 2 kızak eklenir (çarpışma kutuları aynen kalır).
  2. Kamera: gövdenin altına sarı sönümleyici plaka + gimbal + kamera görseli ve
     çalışan bir Gazebo kamera sensörü eklenir.
  3. Pervane renkleri: orijinal pervane mesh'leri kalır, öndeki iki pervane TURUNCU,
     arkadaki iki pervane SİYAH boyanır.
Eklenen görsellerin kütlesi yoktur; uçuş davranışı değişmez.

Kullanım:  python3 -m sancak.sim.model_builder        (ya da: bash setup/setup_models.sh)
"""
from __future__ import annotations

import math
import os
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

STYLE_VERSION = "sancak-iris-v2"
MARKER = ".sancak_style"

# ---------------------------------------------------------------- renkler (r, g, b)
CARBON = (0.07, 0.07, 0.08)
CARBON_LIGHT = (0.16, 0.16, 0.17)
FOAM = (0.78, 0.78, 0.76)
YELLOW = (0.95, 0.80, 0.05)
MOTOR = (0.22, 0.22, 0.24)
ORANGE = (1.00, 0.42, 0.00)
PROP_BLACK = (0.05, 0.05, 0.05)
LENS = (0.05, 0.10, 0.25)

GROUND_Z = -0.195      # base_link'e göre yer seviyesi (orijinal bacak çarpışmalarının alt ucu)
BODY_BOTTOM_Z = -0.03  # Iris gövdesinin alt yüzeyi (yaklaşık); bacak/kamera buraya bağlanır


# ---------------------------------------------------------------- yardımcılar
def _f(v: float) -> str:
    return f"{v:.5f}".rstrip("0").rstrip(".") if v else "0"


def _pose(x=0.0, y=0.0, z=0.0, r=0.0, p=0.0, yw=0.0) -> str:
    return " ".join(_f(v) for v in (x, y, z, r, p, yw))


def _material(color, specular=0.15) -> ET.Element:
    m = ET.Element("material")
    ET.SubElement(m, "ambient").text = " ".join(_f(c) for c in color) + " 1"
    ET.SubElement(m, "diffuse").text = " ".join(_f(c) for c in color) + " 1"
    ET.SubElement(m, "specular").text = f"{specular} {specular} {specular} 1"
    return m


def _visual(name, geom_tag, geom_params: dict, pose: str, color, specular=0.15) -> ET.Element:
    v = ET.Element("visual", name=name)
    ET.SubElement(v, "pose").text = pose
    g = ET.SubElement(ET.SubElement(v, "geometry"), geom_tag)
    for k, val in geom_params.items():
        ET.SubElement(g, k).text = val
    v.append(_material(color, specular))
    return v


def box(name, size, pose, color, specular=0.15):
    return _visual(name, "box", {"size": " ".join(_f(s) for s in size)}, pose, color, specular)


def cyl(name, radius, length, pose, color, specular=0.15):
    return _visual(name, "cylinder", {"radius": _f(radius), "length": _f(length)}, pose, color, specular)


def sphere(name, radius, pose, color, specular=0.15):
    return _visual(name, "sphere", {"radius": _f(radius)}, pose, color, specular)


def cyl_between(name, p1, p2, radius, color, specular=0.15):
    """p1'den p2'ye uzanan silindir (SDF silindiri z ekseni boyuncadır)."""
    dx, dy, dz = (p2[i] - p1[i] for i in range(3))
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    pitch = math.atan2(math.hypot(dx, dy), dz)
    yaw = math.atan2(dy, dx)
    mid = [(p1[i] + p2[i]) / 2 for i in range(3)]
    return cyl(name, radius, length, _pose(*mid, 0, pitch, yaw), color, specular)


def _parse_pose(el) -> list[float]:
    p = el.find("pose") if el is not None else None
    vals = [float(v) for v in (p.text.split() if p is not None and p.text else [])]
    return (vals + [0.0] * 6)[:6]


def _is_mesh(vis: ET.Element) -> bool:
    return vis.find("geometry/mesh") is not None


# ---------------------------------------------------------------- 1) bacaklar
def leg_visuals() -> list[ET.Element]:
    """Resimdeki gibi: gövde altından yana açılan 4 bacak + köpük kaplı 2 kızak."""
    v = []
    skid_y, skid_r, foam_r = 0.13, 0.006, 0.013
    skid_z = GROUND_Z + foam_r                     # köpük yere değer
    for side, sy in (("left", 1), ("right", -1)):
        for fb, sx in (("front", 1), ("rear", -1)):
            top = (0.05 * sx, 0.045 * sy, BODY_BOTTOM_Z + 0.01)
            foot = (0.075 * sx, skid_y * sy, skid_z + skid_r)
            v.append(box(f"sancak_leg_mount_{side}_{fb}", (0.024, 0.024, 0.012),
                         _pose(top[0], top[1], BODY_BOTTOM_Z - 0.002), CARBON_LIGHT))
            v.append(cyl_between(f"sancak_leg_{side}_{fb}", top, foot, 0.0065, CARBON, 0.4))
        v.append(cyl(f"sancak_skid_{side}", skid_r, 0.30,
                     _pose(0, skid_y * sy, skid_z, 0, math.pi / 2, 0), CARBON, 0.4))
        for part, cx in (("front", 0.08), ("rear", -0.08)):
            v.append(cyl(f"sancak_skid_foam_{side}_{part}", foam_r, 0.1,
                         _pose(cx, skid_y * sy, skid_z, 0, math.pi / 2, 0), FOAM, 0.05))
        for end, cx in (("front", 0.15), ("rear", -0.15)):
            v.append(sphere(f"sancak_skid_cap_{side}_{end}", 0.0075, _pose(cx, skid_y * sy, skid_z), CARBON))
    return v


# ---------------------------------------------------------------- 2) kamera
CAM_X, CAM_Z = 0.06, BODY_BOTTOM_Z - 0.045


def camera_visuals() -> list[ET.Element]:
    z0 = BODY_BOTTOM_Z
    v = [box("sancak_cam_damper", (0.06, 0.07, 0.005), _pose(0.05, 0, z0 - 0.003), YELLOW, 0.3)]
    for k, sy in enumerate((1, -1)):
        v.append(sphere(f"sancak_cam_damper_ball_{k}", 0.005, _pose(0.05, 0.028 * sy, z0 - 0.009), YELLOW, 0.3))
    v.append(box("sancak_gimbal_top", (0.04, 0.056, 0.005), _pose(0.055, 0, z0 - 0.015), CARBON_LIGHT))
    for k, sy in enumerate((1, -1)):
        v.append(box(f"sancak_gimbal_arm_{k}", (0.012, 0.004, 0.038),
                     _pose(CAM_X, 0.025 * sy, z0 - 0.034), CARBON_LIGHT))
    v.append(box("sancak_camera_body", (0.034, 0.042, 0.03), _pose(CAM_X, 0, CAM_Z), CARBON, 0.3))
    v.append(cyl("sancak_camera_lens_barrel", 0.011, 0.014,
                 _pose(CAM_X + 0.024, 0, CAM_Z, 0, math.pi / 2, 0), MOTOR, 0.5))
    v.append(cyl("sancak_camera_lens", 0.0075, 0.002,
                 _pose(CAM_X + 0.0315, 0, CAM_Z, 0, math.pi / 2, 0), LENS, 0.9))
    return v


def camera_sensor(topic: str) -> ET.Element:
    s = ET.Element("sensor", name="camera", type="camera")
    ET.SubElement(s, "pose").text = _pose(CAM_X + 0.033, 0, CAM_Z, 0, 0.35, 0)   # öne bakar, ~20° aşağı
    ET.SubElement(s, "always_on").text = "1"
    ET.SubElement(s, "update_rate").text = "15"
    ET.SubElement(s, "visualize").text = "true"
    ET.SubElement(s, "topic").text = topic
    cam = ET.SubElement(s, "camera", name="sancak_cam")
    ET.SubElement(cam, "horizontal_fov").text = "1.3963"
    img = ET.SubElement(cam, "image")
    ET.SubElement(img, "width").text = "640"
    ET.SubElement(img, "height").text = "480"
    ET.SubElement(img, "format").text = "R8G8B8"
    clip = ET.SubElement(cam, "clip")
    ET.SubElement(clip, "near").text = "0.1"
    ET.SubElement(clip, "far").text = "300"
    return s


# ---------------------------------------------------------------- 3) pervane renkleri
def recolor(vis: ET.Element, color) -> None:
    old = vis.find("material")
    if old is not None:
        vis.remove(old)
    vis.append(_material(color, 0.3))


# ---------------------------------------------------------------- model dönüştürme
def restyle_frame(standoffs_root: ET.Element, camera_topic: str) -> ET.Element:
    """iris_with_standoffs'u kopyalar: gövde/pervane mesh'leri kalır, bacaklar + kamera + pervane rengi değişir."""
    model = standoffs_root.find("model") if standoffs_root.tag == "sdf" else standoffs_root
    if model is None:
        raise ValueError("iris_with_standoffs içinde <model> bulunamadı")
    model = ET.fromstring(ET.tostring(model))          # derin kopya

    links = {l.get("name"): l for l in model.findall("link")}
    rotors = {n: l for n, l in links.items() if n and n.startswith("rotor_")}
    if "base_link" not in links or len(rotors) != 4:
        raise ValueError(f"Beklenen base_link + 4 rotor bulunamadı (bulunan: {sorted(links)})")

    # 1) base_link: gövde mesh'i kalır, mesh olmayan görseller (orijinal dikme bacaklar) kalkar
    base = links["base_link"]
    removed = [v for v in base.findall("visual") if not _is_mesh(v) or "leg" in (v.get("name") or "")]
    for v in removed:
        base.remove(v)
    for v in leg_visuals():
        base.append(v)
    # 2) kamera
    for v in camera_visuals():
        base.append(v)
    base.append(camera_sensor(camera_topic))
    # 3) pervane renkleri: ön (x > 0) turuncu, arka siyah
    for name, link in rotors.items():
        color = ORANGE if _parse_pose(link)[0] > 0 else PROP_BLACK
        for v in link.findall("visual"):
            recolor(v, color)
    return model


def build_model_sdf(ardupilot_sdf: str, standoffs_sdf: str, fdm_port: int, camera_topic: str) -> str:
    root = ET.fromstring(ardupilot_sdf)
    outer = root.find("model")
    if outer is None:
        raise ValueError("iris_with_ardupilot içinde <model> bulunamadı")

    frame = restyle_frame(ET.fromstring(standoffs_sdf), camera_topic)
    replaced = False
    for i, child in enumerate(list(outer)):
        if child.tag == "include":
            uri = (child.findtext("uri") or "").strip()
            if uri.endswith("iris_with_standoffs"):
                name = child.findtext("name")
                if name:
                    frame.set("name", name)
                inc_pose = child.find("pose")
                if inc_pose is not None:                    # include'da pose verilmişse onu kullan
                    old = frame.find("pose")
                    if old is not None:
                        frame.remove(old)
                    frame.insert(0, inc_pose)
                outer.remove(child)
                outer.insert(i, frame)
                replaced = True
                break
    if not replaced:
        raise ValueError("iris_with_ardupilot içinde model://iris_with_standoffs include'u bulunamadı")

    port = outer.find(".//plugin[@name='ArduPilotPlugin']/fdm_port_in")
    if port is None:
        raise ValueError("ArduPilotPlugin/fdm_port_in bulunamadı")
    port.text = str(fdm_port)

    ET.indent(root, space="  ")
    return ('<?xml version="1.0"?>\n'
            f"<!-- {STYLE_VERSION}: model_builder.py tarafından üretildi. Elle düzenlemeyin; "
            "görünümü değiştirmek için sancak/sim/model_builder.py dosyasını düzenleyin. -->\n"
            + ET.tostring(root, encoding="unicode") + "\n")


def build_model_config(src_config: str, name: str) -> str:
    root = ET.fromstring(src_config)
    n = root.find("name")
    if n is None:
        n = ET.SubElement(root, "name")
    n.text = name
    desc = root.find("description")
    if desc is not None:
        desc.text = "SANCAK Iris: kızaklı bacaklar, alt kamera, ön turuncu / arka siyah pervaneler"
    ET.indent(root, space="  ")
    return '<?xml version="1.0"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def models_up_to_date(models_dir: Path, n: int) -> bool:
    for i in range(1, n + 1):
        m = models_dir / f"iris_{i}" / MARKER
        if not m.exists() or m.read_text().strip() != STYLE_VERSION:
            return False
    return True


def build(gz_dir: Path, models_dir: Path, n: int = 3, log=print) -> None:
    src_ap = gz_dir / "models" / "iris_with_ardupilot"
    src_fr = gz_dir / "models" / "iris_with_standoffs"
    for d in (src_ap, src_fr):
        if not (d / "model.sdf").exists():
            raise FileNotFoundError(f"Bulunamadı: {d}/model.sdf (ARDUPILOT_GAZEBO_DIR ayarlayın)")
    ap_sdf = (src_ap / "model.sdf").read_text()
    fr_sdf = (src_fr / "model.sdf").read_text()
    ap_cfg = (src_ap / "model.config").read_text()

    models_dir.mkdir(parents=True, exist_ok=True)
    for i in range(1, n + 1):
        dst = models_dir / f"iris_{i}"
        port = 9002 + 10 * (i - 1)
        sdf = build_model_sdf(ap_sdf, fr_sdf, port, f"drone{i}/camera")
        cfg = build_model_config(ap_cfg, f"iris_{i}")
        if dst.exists():
            shutil.rmtree(dst)
        dst.mkdir(parents=True)
        (dst / "model.sdf").write_text(sdf)
        (dst / "model.config").write_text(cfg)
        (dst / MARKER).write_text(STYLE_VERSION + "\n")
        log(f"iris_{i} -> fdm_port_in={port}, kamera topic=/drone{i}/camera")


def main(argv=None) -> int:
    here = Path(__file__).resolve().parents[2]
    gz_dir = Path(os.environ.get("ARDUPILOT_GAZEBO_DIR", Path.home() / "ardupilot_gazebo"))
    n = 3
    if argv is None:
        argv = sys.argv[1:]
    if argv:
        n = int(argv[0])
    try:
        build(gz_dir, here / "models", n)
    except Exception as e:  # noqa: BLE001
        print(f"HATA: {e}", file=sys.stderr)
        return 1
    print("Tamam.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
