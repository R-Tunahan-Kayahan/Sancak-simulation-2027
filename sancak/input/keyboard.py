"""Klavye kumandası (Tk penceresi odaktayken).

Basılı tutulan (sürekli) tuşlar -> tek kumanda girdisi, tüm sürüye uygulanır:
  W/S  ileri/geri   (Manevra Modunda: pitch)
  A/D  sol/sağ      (Manevra Modunda: roll)
  R/F  yüksel/alçal (yalnızca Sürü Hareket Modunda)
  Q/E  yaw sol/sağ  (Hareket Modunda: yön, Manevra Modunda: formasyon rotasyonu)
Tek basışlık komutlar:
  T kalkış   L iniş (RTL)   1 çizgi   2 V   3 ok başı   M mod değiştir
  Z pitch / X roll / C yaw manevrası (yalnızca Manevra Modunda)   SPACE dur
"""
from .. import commands

HOLD = {"w": ("fwd", 1), "s": ("fwd", -1), "d": ("right", 1), "a": ("right", -1),
        "r": ("up", 1), "f": ("up", -1), "e": ("yaw", 1), "q": ("yaw", -1)}
TAP = {"t": ("takeoff", {}), "l": ("land", {}),
       "1": ("formation", {"name": "line"}), "2": ("formation", {"name": "v"}),
       "3": ("formation", {"name": "arrow"}), "m": ("mode", {}),
       "z": ("pitch", {}), "x": ("roll", {}), "c": ("yaw", {}), "space": ("hover", {})}


class KeyboardInput:
    def __init__(self, root, get_swarm, enabled=lambda: True):
        self.root, self.get_swarm, self.enabled = root, get_swarm, enabled
        self.down = set()
        self._release_jobs = {}
        root.bind_all("<KeyPress>", self._press)
        root.bind_all("<KeyRelease>", self._release)
        root.after(50, self._tick)

    @staticmethod
    def _is_text(ev):
        return ev.widget.winfo_class() in ("Entry", "TEntry", "Spinbox", "TSpinbox")

    def _press(self, ev):
        k = ev.keysym.lower()
        if self._is_text(ev) or not self.enabled():
            return
        if k in self._release_jobs:                  # X11 otomatik tekrar sahte release'ini iptal et
            self.root.after_cancel(self._release_jobs.pop(k))
        if k in HOLD:
            self.down.add(k)
        elif k in TAP and k not in self.down:
            self.down.add(k)
            name, kw = TAP[k]
            commands.dispatch(self.get_swarm(), name, **kw)

    def _release(self, ev):
        k = ev.keysym.lower()
        self._release_jobs[k] = self.root.after(40, lambda: self._really_release(k))

    def _really_release(self, k):
        self._release_jobs.pop(k, None)
        self.down.discard(k)

    def _tick(self):
        swarm = self.get_swarm()
        if swarm is not None and self.enabled():
            v = {"fwd": 0, "right": 0, "up": 0, "yaw": 0}
            for k in self.down:
                if k in HOLD:
                    axis, sign = HOLD[k]
                    v[axis] += sign
            swarm.set_inputs(**v)
        self.root.after(50, self._tick)
