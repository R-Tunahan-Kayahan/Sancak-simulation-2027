"""Formasyon taban sınıfı.

Her formasyon, N İHA için gövde çerçevesinde (x=ileri, y=sağ) ofset üretir.
N sabit değildir; döngüyle herhangi bir sürü büyüklüğü için çalışır (KTR 5.9).
Ofsetler sürü MERKEZİNE (ağırlık merkezi) göre ortalanır; böylece pitch/roll/yaw
manevralarında merkez sabit kalır.
"""
import math

H_FACTOR = math.sqrt(3) / 2          # eşkenar üçgen yüksekliği: h = d * 0.866


class Formation:
    name = ""
    label = ""

    def raw_offsets(self, n: int, d: float):
        """i=0 lider. [(x, y), ...] döndürür (merkezlenmemiş)."""
        raise NotImplementedError

    def offsets(self, n: int, d: float):
        raw = self.raw_offsets(n, d)
        cx = sum(p[0] for p in raw) / n
        cy = sum(p[1] for p in raw) / n
        return [(x - cx, y - cy) for x, y in raw]


def wing_slot(i: int):
    """V / Ok başı kanat sırası: (basamak, işaret). i=0 lider."""
    step = (i + 1) // 2
    sign = -1 if i % 2 == 1 else +1
    return step, sign
