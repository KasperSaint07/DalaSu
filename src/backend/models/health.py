"""Internal health state, independent of HTTP and persistence."""
from enum import Enum


class HealthStatus(str, Enum):
    OK = "ok"
