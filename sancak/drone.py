"""Tek bir ArduCopter SITL örneğiyle MAVLink (pymavlink) üzerinden konuşan sınıf.

MAVROS yerine doğrudan pymavlink + TCP kullanılır: KTR 6.1.2'de anlatılan
çoklu-İHA MAVROS/UDP port sorunu bu sayede ortadan kalkar.
"""
import logging
import math
import queue
import threading
import time

from pymavlink import mavutil

from . import config, geo

log = logging.getLogger("sancak.drone")
dlog = logging.getLogger("sancak.dronelog")
_FIX = {0: "yok", 1: "yok", 2: "2D", 3: "3D", 4: "DGPS", 5: "RTK float", 6: "RTK fixed"}

# SET_POSITION_TARGET: konum + yaw kullan, hız/ivme/yaw_rate yok say
_MASK_POS_YAW = 0b0000_1001_1111_1000
_STREAMS = {33: 10, 30: 10, 1: 2, 24: 2}   # GLOBAL_POSITION_INT, ATTITUDE, SYS_STATUS, GPS_RAW_INT (Hz)
_PREARM_BIT = 0x10000000                   # MAV_SYS_STATUS_PREARM_CHECK


class Drone:
    def __init__(self, idx: int):
        self.id = idx
        self.name = f"drone{idx + 1}"
        self.port = config.tcp_port(idx)
        self.conn = None
        self._send_lock = threading.Lock()
        self._stop = threading.Event()
        self._raw_ne = (0.0, 0.0)
        self._alt = 0.0
        self._yaw = 0.0
        self.has_fix = False
        self.ready = False           # ön-arm kontrolleri geçti mi
        self.gps_fix = 0
        self.armed = False
        self.mode = "?"
        self.frame_off = (0.0, 0.0)  # SITL home farkını ortak çerçeveye indirger
        self.events = queue.SimpleQueue()   # (zaman, metin, etiket): GUI'deki İHA paneli bunu okur

    def event(self, text, tag="info"):
        """İHA'ya özel olay günlüğü (bağlantı, arm, mod, konum, slot...)."""
        self.events.put((time.strftime("%H:%M:%S"), text, tag))
        dlog.info("[%s] %s", self.name, text)

    # ------------------------------------------------------------ bağlantı
    def connect(self, timeout=5000):
        t0 = time.time()
        while time.time() - t0 < timeout:
            try:
                self.conn = mavutil.mavlink_connection(
                    f"tcp:127.0.0.1:{self.port}", source_system=255)
                break
            except Exception:
                time.sleep(2)
        if self.conn is None:
            raise TimeoutError(f"{self.name}: tcp:{self.port} bağlantısı kurulamadı")
        if self.conn.wait_heartbeat(timeout=max(5, timeout - (time.time() - t0))) is None:
            raise TimeoutError(f"{self.name}: heartbeat alınamadı")
        for msg_id, hz in _STREAMS.items():
            self._cmd(511, msg_id, int(1e6 / hz))
        threading.Thread(target=self._reader, daemon=True).start()
        log.info("%s bağlandı (sysid=%d, port=%d)", self.name, self.conn.target_system, self.port)
        self.event(f"bağlandı (sysid={self.conn.target_system}, tcp:{self.port})", "ok")

    def close(self):
        self._stop.set()

    def _reader(self):
        while not self._stop.is_set():
            try:
                m = self.conn.recv_match(blocking=True, timeout=1)
            except Exception:
                continue
            if m is None or m.get_srcSystem() != self.conn.target_system:
                continue
            t = m.get_type()
            try:
                self._handle(t, m)
            except Exception:
                log.exception("%s mesaj işleme hatası (%s)", self.name, t)

    def _handle(self, t, m):
        if t == "GLOBAL_POSITION_INT":
            self._raw_ne = geo.latlon_to_ned(m.lat / 1e7, m.lon / 1e7)
            self._alt = m.relative_alt / 1000.0
            self.has_fix = m.lat != 0
        elif t == "SYS_STATUS":
            ready = bool(m.onboard_control_sensors_health & _PREARM_BIT)
            if ready != self.ready:
                self.event("ön-arm kontrolleri geçti, arm'a hazır" if ready
                           else "ön-arm kontrolleri geçmiyor", "ok" if ready else "warn")
            self.ready = ready
        elif t == "GPS_RAW_INT":
            if m.fix_type != self.gps_fix:
                self.event(f"GPS fix: {_FIX.get(m.fix_type, m.fix_type)} ({m.satellites_visible} uydu)")
            self.gps_fix = m.fix_type
        elif t == "STATUSTEXT":
            log.info("[%s] %s", self.name, m.text)
            self.event(f"SITL: {m.text}", "warn" if m.severity <= 4 else "info")
        elif t == "ATTITUDE":
            self._yaw = m.yaw
        elif t == "HEARTBEAT":
            armed = bool(m.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED)
            mode = self.conn.flightmode
            if armed != self.armed:
                self.event("ARM oldu" if armed else "DISARM oldu", "ok")
            if mode != self.mode:
                self.event(f"mod: {mode}", "cmd")
            self.armed, self.mode = armed, mode

    def _cmd(self, command, *p):
        p = list(p) + [0] * (7 - len(p))
        with self._send_lock:
            self.conn.mav.command_long_send(
                self.conn.target_system, self.conn.target_component, command, 0, *p)

    # ------------------------------------------------------------ durum
    def pos(self):
        """Ortak çerçevede (N, E, irtifa)."""
        return (self._raw_ne[0] - self.frame_off[0],
                self._raw_ne[1] - self.frame_off[1], self._alt)

    @property
    def yaw(self):
        return self._yaw

    def wait_fix(self, timeout=120):
        t0 = time.time()
        while time.time() - t0 < timeout:
            if self.has_fix and self.gps_fix >= 3:
                return True
            time.sleep(0.5)
        return False

    def wait_ready(self, timeout=240):
        """ArduPilot ön-arm kontrolleri (GPS, EKF, IMU...) geçene kadar bekler."""
        t0 = time.time()
        while time.time() - t0 < timeout:
            if self.ready:
                return True
            time.sleep(1)
        return False

    def calibrate(self, expected_ne):
        """Ölçülen konum ile Gazebo'daki doğuş konumunu eşleyip ortak çerçeve kurar."""
        self.frame_off = (self._raw_ne[0] - expected_ne[0], self._raw_ne[1] - expected_ne[1])
        log.info("%s çerçeve ofseti: N=%.2f E=%.2f", self.name, *self.frame_off)

    # ------------------------------------------------------------ komutlar
    def set_mode(self, name: str):
        self.event(f"{name} moduna geçiş isteniyor", "cmd")
        mid = self.conn.mode_mapping()[name]
        with self._send_lock:
            self.conn.set_mode(mid)

    def arm(self, timeout=90):
        t0 = time.time()
        last = 0
        while time.time() - t0 < timeout:
            if self.armed:
                return True
            if time.time() - last > 2:
                if last == 0:
                    self.event("ARM komutu gönderiliyor", "cmd")
                self._cmd(400, 1)               # ARM
                last = time.time()
            time.sleep(0.2)
        return False

    def takeoff(self, alt):
        self.event(f"kalkış komutu -> {alt:.0f} m", "cmd")
        self._cmd(22, 0, 0, 0, 0, 0, 0, alt)    # NAV_TAKEOFF

    def wait_altitude(self, alt, timeout=60):
        t0 = time.time()
        while time.time() - t0 < timeout:
            if self._alt >= alt * 0.93:
                self.event(f"kalkış irtifasına ulaştı ({self._alt:.1f} m)", "ok")
                return True
            time.sleep(0.2)
        return False

    def wait_disarm(self, timeout=60):
        t0 = time.time()
        while time.time() - t0 < timeout:
            if not self.armed:
                return True
            time.sleep(0.3)
        return False

    def goto(self, n, e, alt, yaw):
        """Ortak çerçevede hedef konum + yaw (rad, kuzeyden saat yönü)."""
        lat, lon = geo.ned_to_latlon(n + self.frame_off[0], e + self.frame_off[1])
        with self._send_lock:
            self.conn.mav.set_position_target_global_int_send(
                0, self.conn.target_system, self.conn.target_component,
                mavutil.mavlink.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT, _MASK_POS_YAW,
                int(lat * 1e7), int(lon * 1e7), float(alt),
                0, 0, 0, 0, 0, 0, float(geo.wrap_pi(yaw)), 0)
