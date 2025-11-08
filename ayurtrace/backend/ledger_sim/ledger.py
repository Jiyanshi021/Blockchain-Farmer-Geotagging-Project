import json, hashlib, os
from datetime import datetime
from typing import Dict, List
from pathlib import Path

STORAGE_DIR = Path(__file__).resolve().parent / "storage"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

def _block_path(batch_id: str) -> Path:
    return STORAGE_DIR / f"{batch_id}.jsonl"

def _calc_hash(block_dict: dict) -> str:
    # stable serialization
    s = json.dumps(block_dict, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(s).hexdigest()

def append_block(batch_id: str, actor_role: str, payload: dict) -> dict:
    path = _block_path(batch_id)
    prev_hash = "GENESIS"
    index = 0
    if path.exists():
        with path.open("r", encoding="utf-8") as f:
            last = None
            for line in f:
                if line.strip():
                    last = json.loads(line)
            if last:
                prev_hash = last["hash"]
                index = last["index"] + 1
    block = {
        "index": index,
        "prev_hash": prev_hash,
        "timestamp": datetime.utcnow().isoformat(),
        "actor_role": actor_role,
        "payload": payload,
    }
    block["hash"] = _calc_hash(block)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(block, default=str) + "\n")
    return block

def get_history(batch_id: str) -> List[dict]:
    path = _block_path(batch_id)
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]

def head_hash(batch_id: str) -> str | None:
    hist = get_history(batch_id)
    return hist[-1]["hash"] if hist else None

def verify_chain(batch_id: str) -> bool:
    hist = get_history(batch_id)
    prev = "GENESIS"
    for i, b in enumerate(hist):
        if b["index"] != i: return False
        if b["prev_hash"] != prev: return False
        if _calc_hash({k:v for k,v in b.items() if k!="hash"}) != b["hash"]:
            return False
        prev = b["hash"]
    return True
