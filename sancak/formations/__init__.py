"""Formasyon kayıt defteri. Yeni formasyon: yeni dosya + buraya ekle."""
from .line import LineFormation
from .v_formation import VFormation
from .arrow import ArrowFormation

FORMATIONS = {f.name: f for f in (LineFormation(), VFormation(), ArrowFormation())}


def get_formation(name: str):
    return FORMATIONS.get(name, FORMATIONS["line"])
