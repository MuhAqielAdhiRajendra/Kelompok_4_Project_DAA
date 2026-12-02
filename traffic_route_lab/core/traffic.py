"""Tingkat kepadatan lalu lintas dan pengalinya terhadap waktu tempuh."""
from enum import Enum


class TrafficLevel(Enum):
    LOW = ("Lancar", 1.0, "#78909c")
    MEDIUM = ("Ramai", 1.5, "#fbc02d")
    HIGH = ("Padat", 2.2, "#f57c00")
    JAM = ("Macet", 3.5, "#d32f2f")

    def __init__(self, label, multiplier, color):
        self.label = label
        self.multiplier = multiplier
        self.color = color
