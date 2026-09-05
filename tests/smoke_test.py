"""Minimal API smoke test. Start the backend first: uvicorn app:app --port 8000"""
import json
import sys
from urllib.request import Request, urlopen

BASE = "http://127.0.0.1:8000"

def get(path):
    with urlopen(BASE + path, timeout=5) as r:
        return r.status, json.loads(r.read().decode())

def post(path, payload):
    req = Request(BASE + path, data=json.dumps(payload).encode(), headers={"Content-Type":"application/json"}, method="POST")
    with urlopen(req, timeout=5) as r:
        return r.status, json.loads(r.read().decode())

status, health = get("/health")
assert status == 200 and health["status"] == "ok"
status, metrics = get("/metrics")
assert status == 200 and "test" in metrics and "validation" in metrics

payload = {
    "transaction_id": "SMOKE-001",
    "amount": 2500,
    "transaction_date": "2026-08-30",
    "transaction_time": "14:30",
    "product_type": "W",
    "payment_network": "visa",
    "card_type": "debit",
    "email_domain": "gmail.com",
    "device_type": "desktop",
    "billing_location": "Hyderabad",
    "shipping_location": "Hyderabad",
}
status, result = post("/risk", payload)
assert status == 200
assert 0 <= result["fraud_probability"] <= 1
assert result["action"] in {"APPROVE", "VERIFY", "REVIEW"}
assert result["risk_level"] in {"LOW", "MEDIUM", "HIGH"}
print("RazorShield smoke test: PASS")
