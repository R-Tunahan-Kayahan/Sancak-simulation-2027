"""V formasyonu (KTR 5.4): lider en önde, takipçiler sağ/sol arkada."""
from .base import Formation, H_FACTOR, wing_slot


class VFormation(Formation):
    name = "v"
    label = "V"

    def raw_offsets(self, n, d):
        h = d * H_FACTOR
        offs = [(0.0, 0.0)]
        for i in range(1, n):
            step, sign = wing_slot(i)
            offs.append((-h * step, sign * (d / 2) * step))
        return offs
