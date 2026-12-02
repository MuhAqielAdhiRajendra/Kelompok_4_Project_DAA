from dataclasses import dataclass


@dataclass(slots=True)
class Node:
    """Persimpangan. x, y = koordinat scene (piksel Web Mercator), lat/lon = posisi geografis."""
    id: str
    name: str
    x: float
    y: float
    type: str  # intersection / roundabout / landmark
    lat: float
    lon: float
