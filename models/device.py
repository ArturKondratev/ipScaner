"""Модель данных устройства"""

from dataclasses import dataclass
from datetime import datetime
from typing import List


@dataclass
class DeviceInfo:
    """Полная информация об устройстве"""
    ip: str
    mac: str = "Unknown"
    vendor: str = "Unknown"
    hostname: str = "Unknown"
    status: str = "Offline"
    response_time: str = "N/A"
    ports: List[int] = None
    os_guess: str = "Unknown"
    ttl: int = 0
    is_local: bool = False
    last_seen: str = ""
    
    def __post_init__(self):
        if self.ports is None:
            self.ports = []
        if not self.last_seen:
            self.last_seen = datetime.now().strftime("%H:%M:%S")


