"""Ok Başı formasyonu (KTR 5.4): lider merkezin gerisinde, takipçiler sağ/sol önde.

Not: ÖTR'de lider önde tanımlanmıştı; KTR'deki tanım esas alındı.
Yönü çevirmek için aşağıdaki FORWARD işaretini -1 yapın.
"""
from .base import Formation, H_FACTOR, wing_slot

FORWARD = +1


class ArrowFormation(Formation):
    name = "arrow"
    label = "Ok Başı"

    def raw_offsets(self, n, d):
        h = d * H_FACTOR
        offs = [(0.0, 0.0)]
        for i in range(1, n):
            step, sign = wing_slot(i)
            offs.append((FORWARD * h * step, sign * (d / 2) * step))
        return offs
