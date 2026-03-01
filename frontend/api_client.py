import httpx
import os
from dotenv import load_dotenv

load_dotenv()

BASE_URL = os.getenv("FASTAPI_BASE_URL", "http://localhost:8000")
TIMEOUT = 10.0


def get(endpoint: str) -> list | dict:
    with httpx.Client(timeout=TIMEOUT) as client:
        r = client.get(f"{BASE_URL}{endpoint}")
        r.raise_for_status()
        return r.json()


def post(endpoint: str, payload: dict) -> dict:
    with httpx.Client(timeout=TIMEOUT) as client:
        r = client.post(f"{BASE_URL}{endpoint}", json=payload)
        r.raise_for_status()
        return r.json()


def patch(endpoint: str, payload: dict) -> dict:
    with httpx.Client(timeout=TIMEOUT) as client:
        r = client.patch(f"{BASE_URL}{endpoint}", json=payload)
        r.raise_for_status()
        return r.json()


def delete(endpoint: str) -> None:
    with httpx.Client(timeout=TIMEOUT) as client:
        r = client.delete(f"{BASE_URL}{endpoint}")
        r.raise_for_status()


def upload_csv(endpoint: str, file_bytes: bytes, filename: str) -> dict:
    with httpx.Client(timeout=TIMEOUT) as client:
        r = client.post(
            f"{BASE_URL}{endpoint}",
            files={"file": (filename, file_bytes, "text/csv")},
        )
        r.raise_for_status()
        return r.json()


# ----- Table-specific helpers -----

def fetch_table(table: str) -> list:
    endpoint_map = {
        "Part Type":         "/part-types/",
        "Part":              "/parts/",
        "Site":              "/sites/",
        "Supplier":          "/suppliers/",
        "On Hand":           "/on-hand/",
        "Scheduled Receipt": "/scheduled-receipts/",
        "Demand Order":      "/demand-orders/",
    }
    return get(endpoint_map[table])


def delete_record(table: str, record_id) -> None:
    endpoint_map = {
        "Part Type":         f"/part-types/{record_id}",
        "Part":              f"/parts/{record_id}",
        "Site":              f"/sites/{record_id}",
        "Supplier":          f"/suppliers/{record_id}",
        "On Hand":           f"/on-hand/{record_id}",
        "Scheduled Receipt": f"/scheduled-receipts/{record_id}",
        "Demand Order":      f"/demand-orders/{record_id}",
    }
    delete(endpoint_map[table])


def upload_table_csv(table: str, file_bytes: bytes, filename: str) -> dict:
    endpoint_map = {
        "Part Type":         "/part-types/upload-csv/",
        "Part":              "/parts/upload-csv/",
        "Site":              "/sites/upload-csv/",
        "Supplier":          "/suppliers/upload-csv/",
        "On Hand":           "/on-hand/upload-csv/",
        "Scheduled Receipt": "/scheduled-receipts/upload-csv/",
        "Demand Order":      "/demand-orders/upload-csv/",
    }
    return upload_csv(endpoint_map[table], file_bytes, filename)