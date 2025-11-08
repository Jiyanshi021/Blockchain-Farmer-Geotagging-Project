from pydantic import BaseModel, Field, validator
from typing import List, Optional, Literal
from datetime import datetime

Role = Literal["farmer", "processor", "lab", "manufacturer"]

class CollectionEvent(BaseModel):
    event_type: Literal["collection"] = "collection"
    batch_id: str
    species: str = "Ashwagandha"
    collector_id: str
    lat: float
    lon: float
    timestamp: datetime




class ProcessingStep(BaseModel):
    event_type: Literal["processing"] = "processing"
    batch_id: str
    step: Literal["drying", "grading", "powdering", "packing"]
    org_id: str
    notes: Optional[str] = None
    timestamp: datetime

class QualityTest(BaseModel):
    event_type: Literal["quality"] = "quality"
    batch_id: str
    lab_id: str
    withanolides_pct: float
    moisture_pct: float
    heavy_metals_ppm: float
    result: Literal["pass", "fail"]
    timestamp: datetime

class Block(BaseModel):
    index: int
    prev_hash: str
    timestamp: datetime
    actor_role: Role
    payload: dict         # stores one of the event dicts above
    hash: str

class BatchState(BaseModel):
    batch_id: str
    status: Literal["created","collected","processed","quality_passed","finalized"] = "created"
    head_hash: Optional[str] = None
