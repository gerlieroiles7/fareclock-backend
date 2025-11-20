# test_shifts.py
import requests
from datetime import datetime, timedelta

BASE_URL = "http://127.0.0.1:8000"

# Replace with your existing worker ID
WORKER_ID = "f5cf3a76-047e-4d1f-ac4e-eba53ab9f0dc"

def create_shift(worker_id, start, end):
    data = {
        "worker_id": worker_id,
        "start": start.isoformat(),
        "end": end.isoformat()
    }
    response = requests.post(f"{BASE_URL}/shifts", json=data)
    return response

def test_overlap_shift():
    print("Testing overlapping shift...")
    start = datetime(2025, 11, 19, 8, 0)
    end = datetime(2025, 11, 19, 12, 0)
    r = create_shift(WORKER_ID, start, end)
    print(r.status_code, r.text)  # Should be 400 with overlap error

def test_long_shift():
    print("Testing shift > 12 hours...")
    start = datetime(2025, 11, 19, 0, 0)
    end = datetime(2025, 11, 20, 1, 0)  # 25 hours
    r = create_shift(WORKER_ID, start, end)
    print(r.status_code, r.text)  # Should be 400 with duration error

def test_valid_shift():
    print("Testing valid shift...")
    start = datetime(2025, 11, 19, 10, 0)
    end = datetime(2025, 11, 19, 14, 0)
    r = create_shift(WORKER_ID, start, end)
    print(r.status_code, r.text)  # Should be 200

def test_timezone_change():
    print("Testing timezone change...")
    tz_data = {"timezone": "Asia/Manila"}
    r = requests.post(f"{BASE_URL}/timezone", json=tz_data)
    print(r.status_code, r.text)

    r = requests.get(f"{BASE_URL}/shifts")
    print("Shifts after timezone change:")
    print(r.json())

if __name__ == "__main__":
    test_overlap_shift()
    test_long_shift()
    test_valid_shift()
    test_timezone_change()
