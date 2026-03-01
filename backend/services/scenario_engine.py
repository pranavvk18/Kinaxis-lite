"""
Scenario Planning Engine
Saves scenarios to PostgreSQL via SQLAlchemy.
All CRUD operations hit the DB — scenarios persist across server restarts.
"""

from sqlalchemy.orm import Session
from backend.models.on_hand import OnHand
from backend.models.scheduled_receipt import ScheduledReceipt
from backend.models.demand_order import DemandOrder
from backend.models.part import Part
from backend.models.site import Site
from backend.models.scenario import Scenario
from datetime import date, timedelta
from copy import deepcopy
import uuid


# ── Snapshot current DB into plain dicts ─────────────────────────────────────
def _get_base_data(db: Session) -> dict:
    on_hand = [
        {"part_id": r.part_id, "site_id": r.site_id, "quantity": r.quantity}
        for r in db.query(OnHand).all()
    ]
    receipts = [
        {
            "part_id": r.part_id, "supplier_id": r.supplier_id,
            "site_id": r.site_id, "quantity": r.quantity,
            "expected_date": r.expected_date, "status": r.status,
        }
        for r in db.query(ScheduledReceipt).filter(ScheduledReceipt.status != "Cancelled").all()
    ]
    orders = [
        {
            "order_id": r.order_id, "part_id": r.part_id,
            "site_id": r.site_id, "quantity_required": r.quantity_required,
            "due_date": r.due_date, "status": r.status,
        }
        for r in db.query(DemandOrder).filter(DemandOrder.status == "Open").all()
    ]
    parts = {
        p.part_id: {"name": p.name, "lead_time": p.lead_time}
        for p in db.query(Part).all()
    }
    sites = {s.site_id: s.site_name for s in db.query(Site).all()}

    return {"on_hand": on_hand, "receipts": receipts,
            "orders": orders, "parts": parts, "sites": sites}


# ── Apply scenario parameters to snapshot ────────────────────────────────────
def _apply_scenario_params(base: dict, params: dict) -> dict:
    data = deepcopy(base)

    demand_pct   = params.get("demand_change_pct", 0)
    supply_delay = params.get("supply_delay_days", 0)
    onhand_adj   = params.get("onhand_adjustment", 0)
    lead_factor  = params.get("lead_time_factor", 1.0)

    if demand_pct != 0:
        multiplier = 1 + demand_pct / 100
        for o in data["orders"]:
            o["quantity_required"] = max(0, round(o["quantity_required"] * multiplier, 2))

    if supply_delay != 0:
        for r in data["receipts"]:
            new_date = r["expected_date"] + timedelta(days=int(supply_delay))
            r["expected_date"] = new_date
            if new_date < date.today() and supply_delay > 0:
                r["status"] = "Late"

    if onhand_adj != 0:
        for oh in data["on_hand"]:
            oh["quantity"] = max(0, oh["quantity"] + onhand_adj)

    if lead_factor != 1.0:
        for part_id, pdata in data["parts"].items():
            pdata["lead_time"] = round(pdata["lead_time"] * lead_factor)

    return data


# ── Run balancing engine on in-memory data ────────────────────────────────────
def _run_balancing_on_data(data: dict) -> dict:
    parts = data["parts"]
    sites = data["sites"]

    on_hand_map  = {}
    receipt_map  = {}
    demand_map   = {}
    late_map     = {}

    for oh in data["on_hand"]:
        key = (oh["part_id"], oh["site_id"])
        on_hand_map[key] = oh["quantity"]

    for r in data["receipts"]:
        key = (r["part_id"], r["site_id"])
        receipt_map[key] = receipt_map.get(key, 0) + r["quantity"]
        if r["status"] == "Late":
            late_map[key] = late_map.get(key, 0) + 1

    for o in data["orders"]:
        key = (o["part_id"], o["site_id"])
        demand_map[key] = demand_map.get(key, 0) + o["quantity_required"]

    exceptions     = []
    part_balances  = []
    shortage_count = 0
    excess_count   = 0
    late_count     = 0

    all_keys = set(list(on_hand_map.keys()) + list(demand_map.keys()))

    for key in all_keys:
        part_id, site_id = key
        part_name    = parts.get(part_id, {}).get("name", part_id)
        site_name    = sites.get(site_id, site_id)
        on_hand_qty  = on_hand_map.get(key, 0)
        receipt_qty  = receipt_map.get(key, 0)
        demand_qty   = demand_map.get(key, 0)
        total_supply = on_hand_qty + receipt_qty
        net_position = round(total_supply - demand_qty, 2)
        fill_rate    = round((total_supply / demand_qty * 100) if demand_qty > 0 else 100.0, 1)

        status = "Balanced"
        if net_position < 0:
            status = "Shortage"
            shortage_count += 1
            exceptions.append({
                "exception_type": "SHORTAGE",
                "severity": "High" if net_position < -100 else "Medium",
                "part_id": part_id, "part_name": part_name, "site_name": site_name,
                "net_position": net_position, "fill_rate_pct": fill_rate,
                "action": f"Shortage of {abs(net_position)} units.",
            })
        elif demand_qty > 0 and total_supply > demand_qty * 2:
            status = "Excess"
            excess_count += 1

        late_cnt = late_map.get(key, 0)
        if late_cnt > 0:
            late_count += late_cnt
            exceptions.append({
                "exception_type": "LATE RECEIPT",
                "severity": "High",
                "part_id": part_id, "part_name": part_name, "site_name": site_name,
                "net_position": net_position, "fill_rate_pct": fill_rate,
                "action": f"{late_cnt} receipt(s) now late due to supply delay.",
            })

        part_balances.append({
            "part_id": part_id, "part_name": part_name, "site_name": site_name,
            "on_hand": round(on_hand_qty, 2),
            "scheduled_receipts": round(receipt_qty, 2),
            "total_supply": round(total_supply, 2),
            "total_demand": round(demand_qty, 2),
            "net_position": net_position,
            "fill_rate_pct": fill_rate,
            "status": status,
        })

    return {
        "exceptions": exceptions,
        "part_balances": part_balances,
        "summary": {
            "total_parts_tracked": len(all_keys),
            "shortage_count": shortage_count,
            "excess_count": excess_count,
            "late_receipt_count": late_count,
            "total_exceptions": len(exceptions),
        },
    }


# ── Public API — all DB-backed ────────────────────────────────────────────────

def create_scenario(db: Session, name: str, description: str, params: dict) -> dict:
    """Create scenario, run engine, save to PostgreSQL."""
    scenario_id  = str(uuid.uuid4())[:8]
    base_data    = _get_base_data(db)
    modified     = _apply_scenario_params(base_data, params)
    results      = _run_balancing_on_data(modified)
    base_results = _run_balancing_on_data(base_data)

    # Serialize dates to strings so JSONB can store them
    def serialize(obj):
        if isinstance(obj, date):
            return obj.isoformat()
        return obj

    import json
    params_clean  = json.loads(json.dumps(params,       default=str))
    results_clean = json.loads(json.dumps(results,      default=str))
    base_clean    = json.loads(json.dumps(base_results, default=str))

    db_obj = Scenario(
        scenario_id  = scenario_id,
        name         = name,
        description  = description or "",
        params       = params_clean,
        results      = results_clean,
        base_results = base_clean,
    )
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)

    return _scenario_to_dict(db_obj)


def get_all_scenarios(db: Session) -> list:
    """Return all scenarios from DB."""
    rows = db.query(Scenario).order_by(Scenario.created_at.desc()).all()
    return [
        {
            "scenario_id": s.scenario_id,
            "name":        s.name,
            "description": s.description,
            "params":      s.params,
            "created_at":  str(s.created_at),
            "summary":     s.results.get("summary", {}),
        }
        for s in rows
    ]


def get_scenario(db: Session, scenario_id: str) -> dict | None:
    row = db.query(Scenario).filter(Scenario.scenario_id == scenario_id).first()
    if not row:
        return None
    return _scenario_to_dict(row)


def delete_scenario(db: Session, scenario_id: str) -> bool:
    row = db.query(Scenario).filter(Scenario.scenario_id == scenario_id).first()
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True


def compare_scenarios(db: Session, scenario_id_a: str, scenario_id_b: str = None) -> dict:
    """Compare scenario A vs Base Plan or vs scenario B."""
    sc_a = db.query(Scenario).filter(Scenario.scenario_id == scenario_id_a).first()
    if not sc_a:
        return {"error": f"Scenario {scenario_id_a} not found"}

    results_a = sc_a.results
    label_a   = sc_a.name

    if scenario_id_b:
        sc_b = db.query(Scenario).filter(Scenario.scenario_id == scenario_id_b).first()
        if not sc_b:
            return {"error": f"Scenario {scenario_id_b} not found"}
        results_b = sc_b.results
        label_b   = sc_b.name
    else:
        # Compare vs live base plan
        base_data = _get_base_data(db)
        results_b = _run_balancing_on_data(base_data)
        label_b   = "Base Plan"

    bal_a = {(r["part_id"], r["site_name"]): r for r in results_a["part_balances"]}
    bal_b = {(r["part_id"], r["site_name"]): r for r in results_b["part_balances"]}
    all_keys = set(list(bal_a.keys()) + list(bal_b.keys()))

    comparison = []
    for key in sorted(all_keys):
        row_a = bal_a.get(key, {})
        row_b = bal_b.get(key, {})
        net_a = row_a.get("net_position", 0)
        net_b = row_b.get("net_position", 0)
        comparison.append({
            "part_name":            row_a.get("part_name") or row_b.get("part_name", key[0]),
            "site_name":            key[1],
            f"net_{label_b}":       round(net_b, 2),
            f"net_{label_a}":       round(net_a, 2),
            "delta":                round(net_a - net_b, 2),
            f"fill_{label_b}":      row_b.get("fill_rate_pct", 0),
            f"fill_{label_a}":      row_a.get("fill_rate_pct", 0),
        })

    sum_a = results_a["summary"]
    sum_b = results_b["summary"]

    return {
        "label_base":       label_b,
        "label_scenario":   label_a,
        "summary_base":     sum_b,
        "summary_scenario": sum_a,
        "summary_delta": {
            "shortage_delta": sum_a["shortage_count"]      - sum_b["shortage_count"],
            "excess_delta":   sum_a["excess_count"]        - sum_b["excess_count"],
            "late_delta":     sum_a["late_receipt_count"]  - sum_b["late_receipt_count"],
        },
        "comparison": comparison,
    }


def _scenario_to_dict(s: Scenario) -> dict:
    return {
        "scenario_id":  s.scenario_id,
        "name":         s.name,
        "description":  s.description,
        "params":       s.params,
        "results":      s.results,
        "base_results": s.base_results,
        "created_at":   str(s.created_at),
    }