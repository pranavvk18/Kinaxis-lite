"""
Inventory Position Engine
Computes week-by-week projected inventory per part per site.

Logic per week:
  Projected Stock = Previous Stock + Scheduled Receipts due this week - Demand Orders due this week
"""

from datetime import date, timedelta
from sqlalchemy.orm import Session
from backend.models.on_hand import OnHand
from backend.models.scheduled_receipt import ScheduledReceipt
from backend.models.demand_order import DemandOrder
from backend.models.part import Part
from backend.models.site import Site


def get_week_ranges(num_weeks: int = 8) -> list[tuple[date, date]]:
    """Return list of (week_start, week_end) tuples starting from today."""
    today = date.today()
    # Start from Monday of current week
    start = today - timedelta(days=today.weekday())
    weeks = []
    for i in range(num_weeks):
        week_start = start + timedelta(weeks=i)
        week_end = week_start + timedelta(days=6)
        weeks.append((week_start, week_end))
    return weeks


def compute_inventory_position(db: Session, num_weeks: int = 8) -> list[dict]:
    """
    Returns a list of rows, each row representing a part-site combination
    with projected inventory for each week.
    """
    weeks = get_week_ranges(num_weeks)

    # Fetch all on-hand records
    on_hand_records = db.query(OnHand).all()

    results = []

    for oh in on_hand_records:
        part_id = oh.part_id
        site_id = oh.site_id

        # Get part and site names
        part = db.query(Part).filter(Part.part_id == part_id).first()
        site = db.query(Site).filter(Site.site_id == site_id).first()

        part_name = part.name if part else part_id
        site_name = site.site_name if site else site_id

        # Build weekly projected inventory
        running_stock = oh.quantity
        week_data = {}
        weekly_supply = {}
        weekly_demand = {}

        for week_start, week_end in weeks:
            label = f"Wk {week_start.strftime('%d %b')}"

            # Scheduled receipts in this week for this part+site
            receipts = db.query(ScheduledReceipt).filter(
                ScheduledReceipt.part_id == part_id,
                ScheduledReceipt.site_id == site_id,
                ScheduledReceipt.expected_date >= week_start,
                ScheduledReceipt.expected_date <= week_end,
                ScheduledReceipt.status != "Cancelled",
            ).all()
            supply_qty = sum(r.quantity for r in receipts)

            # Demand orders due this week for this part+site
            orders = db.query(DemandOrder).filter(
                DemandOrder.part_id == part_id,
                DemandOrder.site_id == site_id,
                DemandOrder.due_date >= week_start,
                DemandOrder.due_date <= week_end,
                DemandOrder.status == "Open",
            ).all()
            demand_qty = sum(o.quantity_required for o in orders)

            running_stock = running_stock + supply_qty - demand_qty

            week_data[label] = round(running_stock, 2)
            weekly_supply[label] = round(supply_qty, 2)
            weekly_demand[label] = round(demand_qty, 2)

        row = {
            "part_id": part_id,
            "part_name": part_name,
            "site_id": site_id,
            "site_name": site_name,
            "on_hand": oh.quantity,
            "weekly_position": week_data,
            "weekly_supply": weekly_supply,
            "weekly_demand": weekly_demand,
            "has_shortage": any(v < 0 for v in week_data.values()),
        }
        results.append(row)

    return results