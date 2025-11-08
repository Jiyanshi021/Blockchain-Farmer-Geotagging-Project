# ayurtrace/backend/app.py
from datetime import datetime
import io

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from .models import CollectionEvent, ProcessingStep, QualityTest
from .ledger_sim.ledger import append_block, get_history, head_hash, verify_chain
from .rules import check_geofence, check_season, check_quality, next_status
from .services.qr import make_qr_png_bytes

app = FastAPI(title="AyurTrace API", version="0.1.0")

# CORS (allow localhost frontends, tweak as needed)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # lock down later
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# naive in-memory status (for demo). Later: persist this or derive from ledger.
BATCH_STATE: dict[str, str] = {}  # batch_id -> status


@app.post("/events/collect")
async def collect(ev: CollectionEvent):
    if not check_geofence(ev.lat, ev.lon):
        raise HTTPException(status_code=400, detail="Out of approved geofence")
    if not check_season(ev.timestamp):
        raise HTTPException(status_code=400, detail="Outside allowed season")

    block = append_block(ev.batch_id, "farmer", ev.model_dump())
    cur = BATCH_STATE.get(ev.batch_id, "created")
    BATCH_STATE[ev.batch_id] = next_status(cur, "collection")
    return {"ok": True, "block": block, "status": BATCH_STATE[ev.batch_id]}


@app.post("/events/process")
async def process(ev: ProcessingStep):
    block = append_block(ev.batch_id, "processor", ev.model_dump())
    cur = BATCH_STATE.get(ev.batch_id, "created")
    BATCH_STATE[ev.batch_id] = next_status(cur, "processing")
    return {"ok": True, "block": block, "status": BATCH_STATE[ev.batch_id]}


@app.post("/events/quality")
async def quality(ev: QualityTest):
    if not check_quality(ev.withanolides_pct, ev.moisture_pct, ev.heavy_metals_ppm):
        ev.result = "fail"
    block = append_block(ev.batch_id, "lab", ev.model_dump())
    cur = BATCH_STATE.get(ev.batch_id, "created")
    BATCH_STATE[ev.batch_id] = next_status(cur, "quality", ev.result)
    return {"ok": True, "block": block, "status": BATCH_STATE[ev.batch_id]}


@app.get("/batch/{batch_id}/history")
async def history(batch_id: str):
    return {
        "ok": True,
        "valid_chain": verify_chain(batch_id),
        "head_hash": head_hash(batch_id),
        "history": get_history(batch_id),
    }


@app.post("/batch/{batch_id}/finalize")
async def finalize(batch_id: str):
    if BATCH_STATE.get(batch_id) != "quality_passed":
        raise HTTPException(status_code=400, detail="Batch not quality_passed yet")
    block = append_block(batch_id, "manufacturer", {
        "event_type": "finalize",
        "batch_id": batch_id,
        "timestamp": datetime.utcnow().isoformat()
    })
    BATCH_STATE[batch_id] = "finalized"
    return {"ok": True, "block": block, "proof": block["hash"], "status": "finalized"}


@app.get("/batch/{batch_id}/qr")
async def qr(batch_id: str, request: Request):
    proof = head_hash(batch_id) or "NOPROOF"
    base_url = str(request.base_url).rstrip("/")
    url = f"{base_url}/verify?batch={batch_id}&proof={proof}"
    png = make_qr_png_bytes(url)
    return StreamingResponse(io.BytesIO(png), media_type="image/png")


@app.get("/verify")
async def verify(batch: str, proof: str):
    valid = verify_chain(batch)
    head = head_hash(batch)
    return {
        "ok": True,
        "valid_chain": valid,
        "head_matches_proof": (head == proof),
        "batch": batch,
        "proof": proof
    }
