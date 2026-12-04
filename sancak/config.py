"""Tüm ayarlar tek yerde. Yol ve parametreleri buradan değiştirin."""
import math
import os
from pathlib import Path

# ---------------------------------------------------------------- Yollar
PROJECT_DIR = Path(__file__).resolve().parent.parent
ARDUPILOT_DIR = Path(os.environ.get("ARDUPILOT_DIR", Path.home() / "ardupilot"))
ARDUPILOT_GAZEBO_DIR = Path(os.environ.get("ARDUPILOT_GAZEBO_DIR", Path.home() / "ardupilot_gazebo"))
WORLD_FILE = PROJECT_DIR / "worlds" / "sancak_suru.sdf"
MODELS_DIR = PROJECT_DIR / "models"
PARAM_FILE = PROJECT_DIR / "params" / "sancak_swarm.parm"
LOG_DIR = PROJECT_DIR / "logs"

# ---------------------------------------------------------------- Sürü
NUM_DRONES = 3                 # world dosyası 3 İHA için hazır
SPAWN_SPACING = 3.0            # Gazebo'da İHA'lar arası doğu-batı mesafe (m)
GAZEBO_WAIT = 15               # Gazebo açıldıktan sonra SITL öncesi bekleme (s)


def tcp_port(i: int) -> int:
    """ArduPilot SITL instance i için TCP portu (sim_vehicle.py -I i)."""
    return 5760 + 10 * i


# Ortak koordinat çerçevesi (N, E). Gazebo: x = Doğu, y = Kuzey.
SPAWN_NE = [(0.0, (i - (NUM_DRONES - 1) / 2) * SPAWN_SPACING) for i in range(NUM_DRONES)]

# ArduPilot SITL varsayılan home konumu (CMAC)
ORIGIN_LAT = -35.363261
ORIGIN_LON = 149.165230

# ---------------------------------------------------------------- Uçuş
TAKEOFF_ALT = 10.0             # m
ALT_MIN, ALT_MAX = 3.0, 30.0   # m (şartname: 5-30 m)
LAND_ALT = 2.0                 # formasyonla alçalınıp LAND moduna geçilen irtifa
DEFAULT_FORMATION = "line"
FORMATION_SPACING = 7.0        # m (KTR: 7 m)

MOVE_SPEED = 3.0               # m/s   - Sürü Hareket Modu
CLIMB_SPEED = 1.5              # m/s
YAW_RATE_DEG = 30.0            # derece/s - formasyon rotasyonu
MAX_TILT_DEG = 25.0            # Manevra Modu / tek tuş manevra açısı
TILT_RATE_DEG = 20.0           # derece/s
MANEUVER_YAW_RATE_DEG = 45.0   # tek tuş yaw manevrası hızı
OFFSET_EASE_SPEED = 3.0        # m/s - formasyon geçişinde slot yumuşatma

SETTLE_DIST = 1.0              # m - hedef slota bu kadar yaklaşınca "oturdu" sayılır
POS_LOG_S = 3.0                # s - İHA panelinde periyodik konum bilgisi aralığı

CONTROL_HZ = 20                # sürü referans döngüsü
AGENT_HZ = 10                  # her İHA'nın kendi hedef döngüsü

# ---------------------------------------------------------------- APF (KTR 5.6)
APF_RADIUS = 6.0               # d0
APF_K = 20.0
APF_MAX = 2.5                  # toplam itme üst sınırı (m)

# ---------------------------------------------------------------- Joystick / RC
# RC Mode-2 benzeri: sol çubuk = gaz+yaw, sağ çubuk = pitch+roll.
# Eksen numaraları kumandaya göre değişir; `python3 -m sancak.input.joystick` ile test edin.
JOY_AXIS = {"yaw": 0, "up": 1, "right": 3, "fwd": 4}
JOY_INVERT = {"up": True, "fwd": True}
JOY_DEADZONE = 0.12
JOY_BUTTONS = {                # buton no -> (komut, parametreler)
    0: ("takeoff", {}),
    1: ("land", {}),
    2: ("formation", {"name": "line"}),
    3: ("formation", {"name": "v"}),
    4: ("formation", {"name": "arrow"}),
    5: ("mode", {}),
    6: ("pitch", {}),
    7: ("roll", {}),
    8: ("yaw", {}),
    9: ("hover", {}),
}

DEG = math.pi / 180.0
