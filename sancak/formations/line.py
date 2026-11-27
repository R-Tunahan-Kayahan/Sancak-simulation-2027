"""Çizgi formasyonu: tüm İHA'lar hareket yönüne dik eksende yan yana."""
from .base import Formation


class LineFormation(Formation):
    name = "line"
    label = "Çizgi"

    def raw_offsets(self, n, d):
        return [(0.0, (i - (n - 1) / 2) * d) for i in range(n)]
