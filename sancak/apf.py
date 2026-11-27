"""Yapay Potansiyel Alan ile çarpışmadan kaçınma (KTR 5.6).

F = K * (1/d - 1/d0) * (1/d^2),  d < d0   (aksi halde 0)
d0 (6 m) < formasyon mesafesi (7 m) olduğundan normal uçuşta itme sıfırdır;
yalnızca formasyon geçişi / manevra sırasında yaklaşmalarda devreye girer.
"""
import math
from . import config


def repulsion(me, others, d0=config.APF_RADIUS, k=config.APF_K, cap=config.APF_MAX):
    fx = fy = fz = 0.0
    for o in others:
        dx, dy, dz = me[0] - o[0], me[1] - o[1], me[2] - o[2]
        d = math.sqrt(dx * dx + dy * dy + dz * dz)
        if d >= d0:
            continue
        if d < 1e-3:                      # çakışma: rastgele yönde it
            dx, dy, dz, d = 0.0, 1.0, 0.0, 1.0
        dd = max(d, 0.5)
        mag = k * (1.0 / dd - 1.0 / d0) / (dd * dd)
        fx += mag * dx / d
        fy += mag * dy / d
        fz += mag * dz / d
    norm = math.sqrt(fx * fx + fy * fy + fz * fz)
    if norm > cap:
        fx, fy, fz = fx * cap / norm, fy * cap / norm, fz * cap / norm
    return fx, fy, fz
