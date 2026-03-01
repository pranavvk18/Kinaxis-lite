from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import engine, Base

# Register models so Base.metadata knows all tables
from backend.models.part_type import PartType                  # noqa
from backend.models.part import Part                           # noqa
from backend.models.site import Site                           # noqa
from backend.models.supplier import Supplier                   # noqa
from backend.models.on_hand import OnHand                      # noqa
from backend.models.scheduled_receipt import ScheduledReceipt  # noqa
from backend.models.demand_order import DemandOrder            # noqa
from backend.models.scenario import Scenario                   # noqa  ← new

# Import routers directly
from backend.routers.part_type import router as part_type_router
from backend.routers.part import router as part_router
from backend.routers.site import router as site_router
from backend.routers.supplier import router as supplier_router
from backend.routers.on_hand import router as on_hand_router
from backend.routers.scheduled_receipt import router as scheduled_receipt_router
from backend.routers.demand_order import router as demand_order_router

# Month 2 routers
from backend.routers.inventory import router as inventory_router
from backend.routers.balancing import router as balancing_router

# Month 3 routers
from backend.routers.forecasting import router as forecasting_router
from backend.routers.scenario import router as scenario_router

# Create all tables on startup (including new scenario table)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Kinaxis Lite",
    description="Supply Chain Planning Tool - Kinaxis Maestro inspired",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data model routers
app.include_router(part_type_router)
app.include_router(part_router)
app.include_router(site_router)
app.include_router(supplier_router)
app.include_router(on_hand_router)
app.include_router(scheduled_receipt_router)
app.include_router(demand_order_router)

# Month 2 routers
app.include_router(inventory_router)
app.include_router(balancing_router)

# Month 3 routers
app.include_router(forecasting_router)
app.include_router(scenario_router)


@app.get("/")
def root():
    return {"message": "Kinaxis Lite API is running ✅"}


@app.get("/health")
def health():
    return {"status": "ok"}