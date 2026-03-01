"""
Supply vs Demand Balancing Engine
Compares total supply (On Hand + Scheduled Receipts) vs total demand (Open Orders)
per part per site and generates an exception list for planners.

Exception Types:
  - SHORTAGE       : Demand > Supply (projected stock goes negative)
  - EXCESS         : Supply >> Demand by more than a buffer threshold
  - LATE RECEIPT   : Scheduled receipt with status = 'Late'
  - UNCONFIRMED    : Large pending receipts not yet confirmed
"""

from sqlalchemy.orm import Session
from backend.models.on_hand import OnHand
from backend.models.scheduled_receipt import ScheduledReceipt
from backend.models.demand_order import DemandOrder
from backend.models.part import Part
from backend.models.site import Site
from datetime import date


EXCESS_THRESHOLD_MULTIPLIER = 2.0   # Flag excess if supply > 2x demand


def run_balancing_engine(db: Session) -> dict:
    """
    Returns:
      - exceptions: list of exception records for the planner
      - summary: high-level KPI counts
      - part_balances: full balance sheet per part/site
    """
    on_hand_records = db.query(OnHand).all()
    exceptions = []
    part_balances = []
    today = date.today()

    total_shortage_parts = 0
    total_excess_parts = 0
    total_late_receipts = 0
    total_unconfirmed = 0

    for oh in on_hand_records:
        part_id = oh.part_id
        site_id = oh.site_id

        part = db.query(Part).filter(Part.part_id == part_id).first()
        site = db.query(Site).filter(Site.site_id == site_id).first()
        part_name = part.name if part else part_id
        site_name = site.site_name if site else site_id

        # ── Total Supply ──────────────────────────────────────────────────
        confirmed_receipts = db.query(ScheduledReceipt).filter(
            ScheduledReceipt.part_id == part_id,
            ScheduledReceipt.site_id == site_id,
            ScheduledReceipt.status.in_(["Confirmed", "Pending"]),
        ).all()
        total_receipts_qty = sum(r.quantity for r in confirmed_receipts)
        total_supply = oh.quantity + total_receipts_qty

        # ── Total Demand ──────────────────────────────────────────────────
        open_orders = db.query(DemandOrder).filter(
            DemandOrder.part_id == part_id,
            DemandOrder.site_id == site_id,
            DemandOrder.status == "Open",
        ).all()
        total_demand = sum(o.quantity_required for o in open_orders)

        net_position = round(total_supply - total_demand, 2)
        fill_rate = round((total_supply / total_demand * 100) if total_demand > 0 else 100.0, 1)

        # ── Exception: Shortage ───────────────────────────────────────────
        if net_position < 0:
            total_shortage_parts += 1
            exceptions.append({
                "exception_type": "SHORTAGE",
                "severity": "High" if net_position < -100 else "Medium",
                "part_id": part_id,
                "part_name": part_name,
                "site_id": site_id,
                "site_name": site_name,
                "total_supply": round(total_supply, 2),
                "total_demand": round(total_demand, 2),
                "net_position": net_position,
                "fill_rate_pct": fill_rate,
                "action": f"Expedite supply or reduce demand. Shortage of {abs(net_position)} units.",
            })

        # ── Exception: Excess ─────────────────────────────────────────────
        elif total_demand > 0 and total_supply > total_demand * EXCESS_THRESHOLD_MULTIPLIER:
            total_excess_parts += 1
            exceptions.append({
                "exception_type": "EXCESS STOCK",
                "severity": "Low",
                "part_id": part_id,
                "part_name": part_name,
                "site_id": site_id,
                "site_name": site_name,
                "total_supply": round(total_supply, 2),
                "total_demand": round(total_demand, 2),
                "net_position": net_position,
                "fill_rate_pct": fill_rate,
                "action": f"Consider deferring receipts. Excess of {net_position} units (>{EXCESS_THRESHOLD_MULTIPLIER}x demand).",
            })

        # ── Exception: Late Receipts ──────────────────────────────────────
        late_receipts = db.query(ScheduledReceipt).filter(
            ScheduledReceipt.part_id == part_id,
            ScheduledReceipt.site_id == site_id,
            ScheduledReceipt.status == "Late",
        ).all()
        for lr in late_receipts:
            total_late_receipts += 1
            days_late = (today - lr.expected_date).days
            exceptions.append({
                "exception_type": "LATE RECEIPT",
                "severity": "High" if days_late > 7 else "Medium",
                "part_id": part_id,
                "part_name": part_name,
                "site_id": site_id,
                "site_name": site_name,
                "total_supply": round(total_supply, 2),
                "total_demand": round(total_demand, 2),
                "net_position": net_position,
                "fill_rate_pct": fill_rate,
                "action": f"Receipt of {lr.quantity} units is {days_late} day(s) late. Follow up with supplier.",
            })

        # ── Exception: Large Unconfirmed Receipts ─────────────────────────
        pending_receipts = [r for r in confirmed_receipts if r.status == "Pending" and r.quantity > 200]
        for pr in pending_receipts:
            total_unconfirmed += 1
            exceptions.append({
                "exception_type": "UNCONFIRMED RECEIPT",
                "severity": "Low",
                "part_id": part_id,
                "part_name": part_name,
                "site_id": site_id,
                "site_name": site_name,
                "total_supply": round(total_supply, 2),
                "total_demand": round(total_demand, 2),
                "net_position": net_position,
                "fill_rate_pct": fill_rate,
                "action": f"Confirm receipt of {pr.quantity} units expected {pr.expected_date}.",
            })

        part_balances.append({
            "part_id": part_id,
            "part_name": part_name,
            "site_id": site_id,
            "site_name": site_name,
            "on_hand": oh.quantity,
            "scheduled_receipts": round(total_receipts_qty, 2),
            "total_supply": round(total_supply, 2),
            "total_demand": round(total_demand, 2),
            "net_position": net_position,
            "fill_rate_pct": fill_rate,
            "status": "Shortage" if net_position < 0 else ("Excess" if total_demand > 0 and total_supply > total_demand * EXCESS_THRESHOLD_MULTIPLIER else "Balanced"),
        })

    # Sort: shortages first, then by severity
    severity_order = {"High": 0, "Medium": 1, "Low": 2}
    exceptions.sort(key=lambda x: (severity_order.get(x["severity"], 3), x["exception_type"]))

    return {
        "exceptions": exceptions,
        "part_balances": part_balances,
        "summary": {
            "total_parts_tracked": len(on_hand_records),
            "shortage_count": total_shortage_parts,
            "excess_count": total_excess_parts,
            "late_receipt_count": total_late_receipts,
            "unconfirmed_count": total_unconfirmed,
            "total_exceptions": len(exceptions),
        },
    }