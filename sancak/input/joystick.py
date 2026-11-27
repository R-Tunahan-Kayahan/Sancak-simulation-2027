"""USB kumanda / joystick girdisi (pygame). RC verici USB dongle ile de çalışır.

Eksen/buton numaralarını sancak/config.py içinde ayarlayın. Test için:
    python3 -m sancak.input.joystick
"""
import logging
import threading
import time

from .. import commands, config

log = logging.getLogger("sancak.joystick")


class JoystickInput(threading.Thread):
    def __init__(self, get_swarm):
        super().__init__(daemon=True, name="joystick")
        self.get_swarm = get_swarm
        self._run = True

    def stop(self):
        self._run = False

    def run(self):
        try:
            import pygame
        except ImportError:
            log.warning("pygame yok; joystick devre dışı (pip install pygame)")
            return
        pygame.init()
        pygame.joystick.init()
        if pygame.joystick.get_count() == 0:
            log.info("Joystick bulunamadı; yalnızca klavye aktif")
            return
        js = pygame.joystick.Joystick(0)
        js.init()
        log.info("Joystick: %s (%d eksen, %d buton)", js.get_name(), js.get_numaxes(), js.get_numbuttons())
        prev = set()
        while self._run:
            pygame.event.pump()
            swarm = self.get_swarm()
            if swarm is not None:
                vals = {}
                for name, ax in config.JOY_AXIS.items():
                    if ax >= js.get_numaxes():
                        vals[name] = 0.0
                        continue
                    v = js.get_axis(ax)
                    v = 0.0 if abs(v) < config.JOY_DEADZONE else v
                    vals[name] = -v if config.JOY_INVERT.get(name) else v
                swarm.set_inputs(**vals)
                cur = {b for b in range(js.get_numbuttons()) if js.get_button(b)}
                for b in cur - prev:
                    if b in config.JOY_BUTTONS:
                        name, kw = config.JOY_BUTTONS[b]
                        commands.dispatch(swarm, name, **kw)
                prev = cur
            time.sleep(0.05)


if __name__ == "__main__":
    import pygame
    pygame.init()
    pygame.joystick.init()
    js = pygame.joystick.Joystick(0)
    js.init()
    print("Çubukları/butonları oynatın (Ctrl+C çıkış):", js.get_name())
    while True:
        pygame.event.pump()
        print("eksenler:", [round(js.get_axis(i), 2) for i in range(js.get_numaxes())],
              "butonlar:", [b for b in range(js.get_numbuttons()) if js.get_button(b)], end="\r")
        time.sleep(0.1)
