from fastapi import FastAPI, HTTPException
from models import Worker, Shift, TimezoneSetting
from datastore import client
from google.cloud import datastore
from google.cloud import exceptions
from datetime import datetime, timedelta
import uuid
import pytz
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI()

# Allow frontend to access backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://fc-itw-gerlie.web.app"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



# Datastore kinds
KIND_WORKER = "Worker"
KIND_SHIFT = "Shift"
KIND_TIMEZONE = "Timezone"

# -----------------------
# TIMEZONE ENDPOINTS
# -----------------------
@app.get("/timezone")
def get_timezone():
    query = client.query(kind=KIND_TIMEZONE)
    results = list(query.fetch(limit=1))
    if results:
        return {"timezone": results[0]["timezone"]}
    else:
        return {"timezone": "UTC"}  # default

@app.post("/timezone")
def set_timezone(tz: TimezoneSetting):
    # Replace existing timezone
    query = client.query(kind=KIND_TIMEZONE)
    existing = list(query.fetch(limit=1))
    if existing:
        key = existing[0].key
        entity = client.get(key)
        entity.update({"timezone": tz.timezone})
    else:
        key = client.key(KIND_TIMEZONE, "timezone")
        entity = datastore.Entity(key=key)
        entity.update({"timezone": tz.timezone})
    client.put(entity)
    return {"message": "Timezone saved", "timezone": tz.timezone}

# -----------------------
# WORKER ENDPOINTS
# -----------------------
@app.get("/workers")
def list_workers():
    query = client.query(kind=KIND_WORKER)
    results = list(query.fetch())
    return [{"id": w.key.name, "name": w["name"]} for w in results]

@app.post("/workers")
def create_worker(worker: Worker):
    key = client.key(KIND_WORKER, str(uuid.uuid4()))
    entity = datastore.Entity(key=key)
    entity.update({"name": worker.name})
    client.put(entity)
    return {"message": "Worker created", "worker": {"id": key.name, "name": worker.name}}

@app.delete("/workers/{worker_id}")
def delete_worker(worker_id: str):
    key = client.key(KIND_WORKER, worker_id)
    entity = client.get(key)
    if not entity:
        raise HTTPException(status_code=404, detail="Worker not found")
    
    # Optional: delete associated shifts
    query = client.query(kind=KIND_SHIFT)
    query.add_filter("worker_id", "=", worker_id)
    for shift in query.fetch():
        client.delete(shift.key)

    client.delete(key)
    return {"message": "Worker deleted successfully"}


@app.put("/workers/{worker_id}")
def update_worker(worker_id: str, worker: Worker):
    key = client.key(KIND_WORKER, worker_id)
    entity = client.get(key)
    if not entity:
        raise HTTPException(status_code=404, detail="Worker not found")
    
    entity.update({"name": worker.name})
    client.put(entity)
    return {"message": "Worker updated successfully", "worker": {"id": worker_id, "name": worker.name}}

# -----------------------
# SHIFTS ENDPOINTS
# -----------------------
@app.get("/shifts")
def list_shifts():
    query = client.query(kind=KIND_SHIFT)
    results = list(query.fetch())
    shifts = []
    for s in results:
        start = s["start"].isoformat()
        end = s["end"].isoformat()
        duration = (s["end"] - s["start"]).total_seconds() / 3600
        shifts.append({
            "id": s.key.name,
            "worker_id": s["worker_id"],
            "start": start,
            "end": end,
            "duration": duration
        })
    return shifts

@app.post("/shifts")
def create_shift(shift: Shift):
    # 1. Get preferred timezone
    query = client.query(kind=KIND_TIMEZONE)
    tz_results = list(query.fetch(limit=1))
    tz_str = tz_results[0]["timezone"] if tz_results else "UTC"
    tz = pytz.timezone(tz_str)

    # 2. Convert naive datetimes to timezone-aware
    start_dt = tz.localize(shift.start) if shift.start.tzinfo is None else shift.start.astimezone(tz)
    end_dt = tz.localize(shift.end) if shift.end.tzinfo is None else shift.end.astimezone(tz)

    # 3. Validate duration <= 12 hours
    duration_hours = (end_dt - start_dt).total_seconds() / 3600
    if duration_hours <= 0:
        raise HTTPException(status_code=400, detail="End must be after start")
    if duration_hours > 12:
        raise HTTPException(status_code=400, detail="Shift cannot exceed 12 hours")

    # 4. Validate no overlap for same worker
    query = client.query(kind=KIND_SHIFT)
    query.add_filter("worker_id", "=", shift.worker_id)
    existing_shifts = list(query.fetch())
    for s in existing_shifts:
        s_start = s["start"].astimezone(tz)
        s_end = s["end"].astimezone(tz)
        if start_dt < s_end and end_dt > s_start:
            raise HTTPException(status_code=400, detail="Shift overlaps with existing shift")

    # 5. Save to Datastore
    key = client.key(KIND_SHIFT, str(uuid.uuid4()))
    entity = datastore.Entity(key=key)
    entity.update({
        "worker_id": shift.worker_id,
        "start": start_dt,
        "end": end_dt
    })
    client.put(entity)

    return {
        "message": "Shift created",
        "shift": {
            "id": key.name,
            "worker_id": shift.worker_id,
            "start": start_dt.isoformat(),
            "end": end_dt.isoformat(),
            "duration": duration_hours
        }
    }


@app.delete("/shifts/{shift_id}")
def delete_shift(shift_id: str):
    key = client.key(KIND_SHIFT, shift_id)
    entity = client.get(key)
    if not entity:
        raise HTTPException(status_code=404, detail="Shift not found")
    
    client.delete(key)
    return {"message": "Shift deleted successfully"}

@app.put("/shifts/{shift_id}")
def update_shift(shift_id: str, shift: Shift):
    key = client.key(KIND_SHIFT, shift_id)
    entity = client.get(key)
    if not entity:
        raise HTTPException(status_code=404, detail="Shift not found")

    # Read preferred timezone
    tz_key = client.key(KIND_SETTINGS, "preferred_timezone")
    tz_entity = client.get(tz_key)
    preferred_tz = tz_entity["value"] if tz_entity else "UTC"

    # Convert start and end to preferred timezone
    start_local = apply_timezone(shift.start, preferred_tz)
    end_local = apply_timezone(shift.end, preferred_tz)

    # Validate duration <= 12 hours
    duration = (end_local - start_local).total_seconds() / 3600
    if duration > 12:
        raise HTTPException(status_code=400, detail="Shift duration cannot exceed 12 hours")

    # Validate no overlap for same worker
    query = client.query(kind=KIND_SHIFT)
    query.add_filter("worker_id", "=", shift.worker_id)
    existing_shifts = list(query.fetch())

    for s in existing_shifts:
        if s.key.name == shift_id:  # skip same shift
            continue
        
        # Overlap logic
        if not (end_local <= s["start"] or start_local >= s["end"]):
            raise HTTPException(status_code=400, detail="Shift overlaps with existing shift")

    # Update entity
    entity.update({
        "worker_id": shift.worker_id,
        "start": start_local,
        "end": end_local
    })
    client.put(entity)

    return {
        "message": "Shift updated successfully",
        "shift": {
            "id": shift_id,
            "worker_id": shift.worker_id,
            "start": start_local.isoformat(),
            "end": end_local.isoformat(),
            "duration": duration
        }
    }




if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

