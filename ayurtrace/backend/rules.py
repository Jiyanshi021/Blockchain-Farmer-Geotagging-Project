from datetime import datetime
from shapely.geometry import Point, Polygon

# Demo geofence (replace with real region polygon)
APPROVED_POLYGON = Polygon([
    (77.90, 29.10), (78.30, 29.10), (78.30, 29.50), (77.90, 29.50)
])

# Seasonal window for Ashwagandha: Oct(10)–Jan(1)
ALLOWED_MONTHS = {10, 11, 12, 1}

def check_geofence(lat: float, lon: float) -> bool:
    # Geo libs use (x=lon, y=lat)
    return APPROVED_POLYGON.contains(Point(lon, lat))

def check_season(ts: datetime) -> bool:
    return ts.month in ALLOWED_MONTHS

def check_quality(withanolides_pct: float, moisture_pct: float, heavy_metals_ppm: float) -> bool:
    return (withanolides_pct >= 2.5) and (moisture_pct <= 10.0) and (heavy_metals_ppm <= 10.0)

def next_status(current: str, event_type: str, quality_result: str | None = None) -> str:
    if current == "created" and event_type == "collection":
        return "collected"
    if current in {"collected","processed"} and event_type == "processing":
        return "processed"
    if event_type == "quality":
        return "quality_passed" if quality_result == "pass" else current
    return current
