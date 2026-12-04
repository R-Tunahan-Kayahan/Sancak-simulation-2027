"""Loglama: dosyaya + GUI kuyruğuna (kuyruk verilmezse konsola)."""
import logging
import logging.handlers
from . import config


def setup_logging(q=None):
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger("sancak")
    if root.handlers:
        return root
    root.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(name)s] %(message)s", "%H:%M:%S")
    fh = logging.FileHandler(config.LOG_DIR / "sancak.log", encoding="utf-8")
    fh.setFormatter(fmt)
    root.addHandler(fh)
    h = logging.handlers.QueueHandler(q) if q is not None else logging.StreamHandler()
    h.setFormatter(fmt)
    root.addHandler(h)
    # İHA başına olay günlüğü: ana log akışına karışmaz, logs/drones.log dosyasına yazılır
    dl = logging.getLogger("sancak.dronelog")
    dl.propagate = False
    dl.setLevel(logging.INFO)
    dfh = logging.FileHandler(config.LOG_DIR / "drones.log", encoding="utf-8")
    dfh.setFormatter(logging.Formatter("%(asctime)s %(message)s", "%H:%M:%S"))
    dl.addHandler(dfh)
    return root
