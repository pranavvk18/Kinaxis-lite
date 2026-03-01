"""
Seed script — populates the DB with realistic supply chain demo data.
Run from project root: python seed_data.py
Make sure FastAPI is running first: uvicorn backend.main:app --reload
"""

import httpx
from datetime import date, timedelta
import random

BASE = "http://localhost:8000"
client = httpx.Client(timeout=15)


def post(endpoint, payload):
    r = client.post(f"{BASE}{endpoint}", json=payload)
    if r.status_code not in (200, 201):
        print(f"  ⚠️  {endpoint} -> {r.status_code}: {r.text[:120]}")
    return r


def seed_part_types():
    print("🌱 Seeding Part Types...")
    records = [
        {"type_id": "PT-RAW",  "type_name": "Raw Material",   "category": "Input"},
        {"type_id": "PT-WIP",  "type_name": "Work In Process", "category": "Intermediate"},
        {"type_id": "PT-FG",   "type_name": "Finished Good",   "category": "Output"},
        {"type_id": "PT-PKG",  "type_name": "Packaging",       "category": "Input"},
        {"type_id": "PT-CONS", "type_name": "Consumable",      "category": "Indirect"},
    ]
    for r in records:
        post("/part-types/", r)
    print(f"   ✅ {len(records)} Part Types seeded.")


def seed_sites():
    print("🌱 Seeding Sites...")
    records = [
        {"site_id": "SITE-US-01", "site_name": "Chicago Plant",      "region": "North America", "site_type": "Plant"},
        {"site_id": "SITE-US-02", "site_name": "Dallas Warehouse",   "region": "North America", "site_type": "Warehouse"},
        {"site_id": "SITE-EU-01", "site_name": "Berlin DC",          "region": "Europe",        "site_type": "DC"},
        {"site_id": "SITE-AP-01", "site_name": "Singapore Hub",      "region": "APAC",          "site_type": "Warehouse"},
        {"site_id": "SITE-AP-02", "site_name": "Shenzhen Factory",   "region": "APAC",          "site_type": "Plant"},
    ]
    for r in records:
        post("/sites/", r)
    print(f"   ✅ {len(records)} Sites seeded.")


def seed_suppliers():
    print("🌱 Seeding Suppliers...")
    records = [
        {"supplier_id": "SUP-001", "name": "Acme Electronics",   "lead_time": 14, "reliability_score": 95.0, "contact_email": "orders@acme.com",       "country": "USA"},
        {"supplier_id": "SUP-002", "name": "Global Parts Co.",    "lead_time": 21, "reliability_score": 88.0, "contact_email": "supply@globalparts.com", "country": "China"},
        {"supplier_id": "SUP-003", "name": "Euro Components GmbH","lead_time": 10, "reliability_score": 97.5, "contact_email": "info@eurocomp.de",       "country": "Germany"},
        {"supplier_id": "SUP-004", "name": "Pacific Raw Ltd",     "lead_time": 30, "reliability_score": 79.0, "contact_email": "sales@pacificraw.sg",    "country": "Singapore"},
        {"supplier_id": "SUP-005", "name": "FastPack Inc.",       "lead_time": 7,  "reliability_score": 99.0, "contact_email": "ops@fastpack.com",        "country": "USA"},
    ]
    for r in records:
        post("/suppliers/", r)
    print(f"   ✅ {len(records)} Suppliers seeded.")


def seed_parts():
    print("🌱 Seeding Parts...")
    records = [
        {"part_id": "PART-001", "name": "Microcontroller MCU-X",  "description": "32-bit ARM microcontroller",    "uom": "EA",  "lead_time": 45, "part_type_id": "PT-RAW"},
        {"part_id": "PART-002", "name": "Aluminium Chassis",       "description": "Extruded aluminium enclosure",  "uom": "EA",  "lead_time": 20, "part_type_id": "PT-RAW"},
        {"part_id": "PART-003", "name": "PCB Assembly v2",         "description": "Populated PCB board v2.1",      "uom": "EA",  "lead_time": 10, "part_type_id": "PT-WIP"},
        {"part_id": "PART-004", "name": "Smart Sensor Module",     "description": "IoT sensor finished unit",      "uom": "EA",  "lead_time": 5,  "part_type_id": "PT-FG"},
        {"part_id": "PART-005", "name": "Retail Box - Large",      "description": "Cardboard retail packaging",    "uom": "EA",  "lead_time": 7,  "part_type_id": "PT-PKG"},
        {"part_id": "PART-006", "name": "Thermal Paste 10g",       "description": "Thermal interface compound",    "uom": "KG",  "lead_time": 5,  "part_type_id": "PT-CONS"},
        {"part_id": "PART-007", "name": "Power Supply Unit 65W",   "description": "65W AC-DC converter",           "uom": "EA",  "lead_time": 30, "part_type_id": "PT-RAW"},
        {"part_id": "PART-008", "name": "Gateway Device Pro",      "description": "Enterprise IoT gateway",        "uom": "EA",  "lead_time": 5,  "part_type_id": "PT-FG"},
        {"part_id": "PART-009", "name": "Capacitor Array 100pF",   "description": "SMD capacitor array",           "uom": "EA",  "lead_time": 15, "part_type_id": "PT-RAW"},
        {"part_id": "PART-010", "name": "Sub-Assembly Board",      "description": "Intermediate power board",      "uom": "EA",  "lead_time": 8,  "part_type_id": "PT-WIP"},
    ]
    for r in records:
        post("/parts/", r)
    print(f"   ✅ {len(records)} Parts seeded.")


def seed_on_hand():
    print("🌱 Seeding On Hand inventory...")
    site_part_combinations = [
        ("SITE-US-01", "PART-001", 1200),
        ("SITE-US-01", "PART-002", 450),
        ("SITE-US-01", "PART-003", 300),
        ("SITE-US-01", "PART-004", 150),
        ("SITE-US-01", "PART-009", 8000),
        ("SITE-US-02", "PART-004", 500),
        ("SITE-US-02", "PART-005", 2000),
        ("SITE-US-02", "PART-008", 75),
        ("SITE-EU-01", "PART-004", 200),
        ("SITE-EU-01", "PART-008", 40),
        ("SITE-EU-01", "PART-005", 800),
        ("SITE-AP-01", "PART-001", 3000),
        ("SITE-AP-01", "PART-007", 600),
        ("SITE-AP-02", "PART-003", 900),
        ("SITE-AP-02", "PART-010", 400),
    ]
    for site_id, part_id, qty in site_part_combinations:
        post("/on-hand/", {"part_id": part_id, "site_id": site_id, "quantity": qty})
    print(f"   ✅ {len(site_part_combinations)} On Hand records seeded.")


def seed_scheduled_receipts():
    print("🌱 Seeding Scheduled Receipts...")
    today = date.today()
    records = [
        {"part_id": "PART-001", "supplier_id": "SUP-002", "site_id": "SITE-US-01", "quantity": 2000, "expected_date": str(today + timedelta(days=7)),  "status": "Confirmed"},
        {"part_id": "PART-001", "supplier_id": "SUP-002", "site_id": "SITE-AP-01", "quantity": 5000, "expected_date": str(today + timedelta(days=14)), "status": "Confirmed"},
        {"part_id": "PART-002", "supplier_id": "SUP-003", "site_id": "SITE-US-01", "quantity": 300,  "expected_date": str(today + timedelta(days=5)),  "status": "Confirmed"},
        {"part_id": "PART-003", "supplier_id": "SUP-001", "site_id": "SITE-US-01", "quantity": 500,  "expected_date": str(today + timedelta(days=10)), "status": "Pending"},
        {"part_id": "PART-007", "supplier_id": "SUP-004", "site_id": "SITE-AP-01", "quantity": 800,  "expected_date": str(today + timedelta(days=20)), "status": "Pending"},
        {"part_id": "PART-009", "supplier_id": "SUP-002", "site_id": "SITE-US-01", "quantity": 10000,"expected_date": str(today + timedelta(days=3)),  "status": "Confirmed"},
        {"part_id": "PART-005", "supplier_id": "SUP-005", "site_id": "SITE-US-02", "quantity": 3000, "expected_date": str(today + timedelta(days=4)),  "status": "Confirmed"},
        {"part_id": "PART-008", "supplier_id": "SUP-001", "site_id": "SITE-EU-01", "quantity": 50,   "expected_date": str(today - timedelta(days=2)),  "status": "Late"},
        {"part_id": "PART-004", "supplier_id": "SUP-001", "site_id": "SITE-AP-01", "quantity": 300,  "expected_date": str(today + timedelta(days=25)), "status": "Pending"},
        {"part_id": "PART-010", "supplier_id": "SUP-003", "site_id": "SITE-AP-02", "quantity": 600,  "expected_date": str(today + timedelta(days=8)),  "status": "Confirmed"},
    ]
    for r in records:
        post("/scheduled-receipts/", r)
    print(f"   ✅ {len(records)} Scheduled Receipts seeded.")


def seed_demand_orders():
    print("🌱 Seeding Demand Orders...")
    today = date.today()
    customers = ["TechCorp Inc.", "Apex Industries", "NovaStar Ltd.", "BrightPath Systems", "Zenith Manufacturing"]
    records = [
        {"order_id": "DO-0001", "part_id": "PART-004", "site_id": "SITE-US-02", "customer": customers[0], "quantity_required": 200,  "due_date": str(today + timedelta(days=10)), "status": "Open"},
        {"order_id": "DO-0002", "part_id": "PART-004", "site_id": "SITE-EU-01", "customer": customers[1], "quantity_required": 150,  "due_date": str(today + timedelta(days=14)), "status": "Open"},
        {"order_id": "DO-0003", "part_id": "PART-008", "site_id": "SITE-US-02", "customer": customers[2], "quantity_required": 60,   "due_date": str(today + timedelta(days=7)),  "status": "Open"},
        {"order_id": "DO-0004", "part_id": "PART-008", "site_id": "SITE-EU-01", "customer": customers[3], "quantity_required": 30,   "due_date": str(today + timedelta(days=21)), "status": "Open"},
        {"order_id": "DO-0005", "part_id": "PART-004", "site_id": "SITE-AP-01", "customer": customers[4], "quantity_required": 100,  "due_date": str(today + timedelta(days=5)),  "status": "Open"},
        {"order_id": "DO-0006", "part_id": "PART-001", "site_id": "SITE-US-01", "customer": customers[0], "quantity_required": 500,  "due_date": str(today + timedelta(days=30)), "status": "Open"},
        {"order_id": "DO-0007", "part_id": "PART-003", "site_id": "SITE-US-01", "customer": customers[1], "quantity_required": 200,  "due_date": str(today + timedelta(days=18)), "status": "Open"},
        {"order_id": "DO-0008", "part_id": "PART-008", "site_id": "SITE-AP-01", "customer": customers[2], "quantity_required": 25,   "due_date": str(today + timedelta(days=12)), "status": "Open"},
        {"order_id": "DO-0009", "part_id": "PART-004", "site_id": "SITE-US-02", "customer": customers[3], "quantity_required": 300,  "due_date": str(today + timedelta(days=20)), "status": "Open"},
        {"order_id": "DO-0010", "part_id": "PART-002", "site_id": "SITE-US-01", "customer": customers[4], "quantity_required": 100,  "due_date": str(today + timedelta(days=9)),  "status": "Open"},
        {"order_id": "DO-0011", "part_id": "PART-004", "site_id": "SITE-EU-01", "customer": customers[0], "quantity_required": 80,   "due_date": str(today - timedelta(days=1)),  "status": "Fulfilled"},
        {"order_id": "DO-0012", "part_id": "PART-008", "site_id": "SITE-US-02", "customer": customers[1], "quantity_required": 15,   "due_date": str(today - timedelta(days=3)),  "status": "Fulfilled"},
    ]
    for r in records:
        post("/demand-orders/", r)
    print(f"   ✅ {len(records)} Demand Orders seeded.")

def seed_historical_demand():
    """Adds past demand orders spread across recent weeks for forecasting."""
    print("🌱 Seeding Historical Demand Orders for Forecasting...")
    from datetime import date, timedelta
    today = date.today()

    # Generate ~8 weeks of past demand per key part
    history = [
        # PART-004 (Smart Sensor Module) - high demand part
        ("DO-H001", "PART-004", "SITE-US-02", "TechCorp Inc.",    180, -56),
        ("DO-H002", "PART-004", "SITE-US-02", "TechCorp Inc.",    210, -49),
        ("DO-H003", "PART-004", "SITE-US-02", "Apex Industries",  195, -42),
        ("DO-H004", "PART-004", "SITE-US-02", "Apex Industries",  230, -35),
        ("DO-H005", "PART-004", "SITE-US-02", "NovaStar Ltd.",    215, -28),
        ("DO-H006", "PART-004", "SITE-US-02", "NovaStar Ltd.",    250, -21),
        ("DO-H007", "PART-004", "SITE-US-02", "BrightPath",       240, -14),
        ("DO-H008", "PART-004", "SITE-US-02", "BrightPath",       265, -7),

        # PART-008 (Gateway Device Pro)
        ("DO-H009", "PART-008", "SITE-US-02", "TechCorp Inc.",     40, -56),
        ("DO-H010", "PART-008", "SITE-US-02", "TechCorp Inc.",     45, -49),
        ("DO-H011", "PART-008", "SITE-US-02", "Apex Industries",   38, -42),
        ("DO-H012", "PART-008", "SITE-US-02", "Apex Industries",   52, -35),
        ("DO-H013", "PART-008", "SITE-US-02", "NovaStar Ltd.",     47, -28),
        ("DO-H014", "PART-008", "SITE-US-02", "NovaStar Ltd.",     55, -21),
        ("DO-H015", "PART-008", "SITE-US-02", "BrightPath",        60, -14),
        ("DO-H016", "PART-008", "SITE-US-02", "BrightPath",        58, -7),

        # PART-001 (Microcontroller)
        ("DO-H017", "PART-001", "SITE-US-01", "Zenith Mfg.",      400, -56),
        ("DO-H018", "PART-001", "SITE-US-01", "Zenith Mfg.",      450, -49),
        ("DO-H019", "PART-001", "SITE-US-01", "TechCorp Inc.",    420, -42),
        ("DO-H020", "PART-001", "SITE-US-01", "TechCorp Inc.",    480, -35),
        ("DO-H021", "PART-001", "SITE-US-01", "Apex Industries",  460, -28),
        ("DO-H022", "PART-001", "SITE-US-01", "Apex Industries",  510, -21),
        ("DO-H023", "PART-001", "SITE-US-01", "NovaStar Ltd.",    490, -14),
        ("DO-H024", "PART-001", "SITE-US-01", "NovaStar Ltd.",    530, -7),

        # PART-003 (PCB Assembly)
        ("DO-H025", "PART-003", "SITE-US-01", "BrightPath",       150, -56),
        ("DO-H026", "PART-003", "SITE-US-01", "BrightPath",       165, -49),
        ("DO-H027", "PART-003", "SITE-US-01", "Zenith Mfg.",      155, -42),
        ("DO-H028", "PART-003", "SITE-US-01", "Zenith Mfg.",      175, -35),
        ("DO-H029", "PART-003", "SITE-US-01", "TechCorp Inc.",    160, -28),
        ("DO-H030", "PART-003", "SITE-US-01", "TechCorp Inc.",    180, -21),
        ("DO-H031", "PART-003", "SITE-US-01", "Apex Industries",  170, -14),
        ("DO-H032", "PART-003", "SITE-US-01", "Apex Industries",  190, -7),
    ]

    inserted, skipped = 0, 0
    for order_id, part_id, site_id, customer, qty, days_offset in history:
        due = str(today + timedelta(days=days_offset))
        r = post("/demand-orders/", {
            "order_id": order_id,
            "part_id": part_id,
            "site_id": site_id,
            "customer": customer,
            "quantity_required": qty,
            "due_date": due,
            "status": "Fulfilled",
        })
        if r.status_code in (200, 201):
            inserted += 1
        else:
            skipped += 1

    print(f"   ✅ Inserted: {inserted} | Skipped: {skipped}")


if __name__ == "__main__":
    print("\n🚀 Starting Kinaxis Lite seed script...\n")
    # Order matters due to FK relationships
    seed_part_types()
    seed_sites()
    seed_suppliers()
    seed_parts()
    seed_on_hand()
    seed_scheduled_receipts()
    seed_demand_orders()
    seed_historical_demand()
    client.close()
    print("\n✅ All seed data loaded successfully!")
    print("   Open http://localhost:8501 to see your data in Streamlit.")