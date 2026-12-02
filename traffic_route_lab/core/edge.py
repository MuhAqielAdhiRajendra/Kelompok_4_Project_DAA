from dataclasses import dataclass

from core.traffic import TrafficLevel


@dataclass(slots=True)
class Edge:
    """Ruas jalan. distance dalam km, waktu tempuh dalam menit. oneway=True -> hanya source ke target."""
    id: str
    source: str
    target: str
    distance: float
    base_travel_time: float
    road_type: str
    traffic_level: TrafficLevel = TrafficLevel.LOW
    closed: bool = False
    name: str = ""
    geometry: tuple = ()  # titik (lat, lon) sepanjang jalan, dari source ke target
    oneway: bool = False

    @property
    def current_travel_time(self):
        return self.base_travel_time * self.traffic_level.multiplier

    def other(self, node_id):
        return self.target if node_id == self.source else self.source
