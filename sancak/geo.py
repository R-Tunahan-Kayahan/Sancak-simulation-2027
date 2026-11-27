"""Koordinat yardımcıları. Ortak çerçeve: N (kuzey), E (doğu), alt (yukarı +)."""
import math
from . import config

M_PER_DEG = 111319.49


def ned_to_latlon(n: float, e: float):
    lat = config.ORIGIN_LAT + n / M_PER_DEG
    lon = config.ORIGIN_LON + e / (M_PER_DEG * math.cos(math.radians(config.ORIGIN_LAT)))
    return lat, lon


def latlon_to_ned(lat: float, lon: float):
    n = (lat - config.ORIGIN_LAT) * M_PER_DEG
    e = (lon - config.ORIGIN_LON) * M_PER_DEG * math.cos(math.radians(config.ORIGIN_LAT))
    return n, e


def body_to_ned(x: float, y: float, yaw: float):
    """Gövde (x=ileri, y=sağ) -> N/E. yaw: kuzeyden saat yönü (rad)."""
    c, s = math.cos(yaw), math.sin(yaw)
    return x * c - y * s, x * s + y * c


def ned_to_body(n: float, e: float, yaw: float):
    c, s = math.cos(yaw), math.sin(yaw)
    return n * c + e * s, -n * s + e * c


def wrap_pi(a: float) -> float:
    return (a + math.pi) % (2 * math.pi) - math.pi
