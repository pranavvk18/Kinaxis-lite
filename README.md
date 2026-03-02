# Kinaxis Lite 🔗
### A Supply Chain Planning Tool inspired by Kinaxis Maestro
> Built with **FastAPI · Streamlit · PostgreSQL**

---

## 📐 Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        KINAXIS LITE                             │
├───────────────────────┬─────────────────────────────────────────┤
│    FRONTEND           │           BACKEND                       │
│    (Streamlit)        │           (FastAPI)                     │
│                       │                                         │
│  ┌─────────────────┐  │  ┌──────────────┐  ┌────────────────┐  │
│  │  Home Dashboard │◄─┼─►│   Routers    │  │   Services     │  │
│  ├─────────────────┤  │  │  /parts      │  │  balancing_    │  │
│  │  Data Model     │◄─┼─►│  /sites      │  │  engine.py     │  │
│  │  Manager        │  │  │  /suppliers  │  │                │  │
│  ├─────────────────┤  │  │  /on-hand    │  │  inventory_    │  │
│  │  Inventory      │◄─┼─►│  /inventory  │  │  service.py    │  │
│  │  Position       │  │  │  /balancing  │  │                │  │
│  ├─────────────────┤  │  │  /forecasting│  │  forecast_     │  │
│  │  Supply vs      │◄─┼─►│  /scenarios  │  │  engine.py     │  │
│  │  Demand         │  │  └──────┬───────┘  │                │  │
│  ├─────────────────┤  │         │          │  scenario_     │  │
│  │  Demand         │◄─┼─────────┘          │  engine.py     │  │
│  │  Forecasting    │  │                    └───────┬────────┘  │
│  ├─────────────────┤  │                            │           │
│  │  Scenario       │◄─┼────────────────────────────┘           │
│  │  Planning       │  │                                         │
│  └─────────────────┘  │  ┌──────────────────────────────────┐  │
│                       │  │         PostgreSQL DB            │  │
│  api_client.py        │  │  part │ site │ supplier          │  │
│  (httpx calls)        │  │  on_hand │ scheduled_receipt     │  │
│         │             │  │  demand_order │ scenario         │  │
│         └─────────────┼─►└──────────────────────────────────┘  │
└───────────────────────┴─────────────────────────────────────────┘

  Port 8501                          Port 8000
  (Browser)                          (API + DB)
```

---

## ⚙️ Setup & Installation

### Prerequisites
- Python 3.11+
- PostgreSQL installed and running
- Git

---

### 1. Clone the Repository
```bash
git clone https://github.com/pranavvk18/Kinaxis-lite
cd kinaxis-lite
```

### 2. Create & Activate Virtual Environment
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac/Linux
python -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Create PostgreSQL Database
```bash
psql -U postgres
CREATE DATABASE kinaxis_lite;
\q
```

### 5. Configure Environment Variables
Create a `.env` file in the project root:
```env
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/kinaxis_lite
FASTAPI_BASE_URL=http://localhost:8000
```

Also update `alembic.ini` with your password:
```ini
sqlalchemy.url = postgresql://postgres:YOUR_PASSWORD@localhost:5432/kinaxis_lite
```

### 6. Run Database Migrations
```bash
alembic revision --autogenerate -m "initial tables"
alembic upgrade head
```

---

## 🚀 Running the Application

Open **3 terminals**, all from the project root `kinaxis-lite/`:

```bash
# Terminal 1 — Start FastAPI backend
uvicorn backend.main:app --reload --port 8000

# Terminal 2 — Start Streamlit frontend
streamlit run frontend/app.py

# Terminal 3 — Load demo seed data (run only once)
python seed_data.py
```

| Service | URL |
|---|---|
| 🖥️ Streamlit App | http://localhost:8501 |
| ⚡ FastAPI Swagger Docs | http://localhost:8000/docs |

---

## 📦 Features

### 1. 🗄️ Data Model Manager
Mimics Kinaxis Maestro's predefined master data tables. Provides a full grid-based UI to manage all supply chain entities.

**Tables included:**

| Table | Description |
|---|---|
| Part Type | Classifications — Raw Material, WIP, Finished Good |
| Part | Master part catalogue with UOM and lead times |
| Site | Plants, Warehouses, and Distribution Centers |
| Supplier | Vendor master with reliability scores |
| On Hand | Current inventory levels per part per site |
| Scheduled Receipt | Inbound supply orders with expected dates |
| Demand Order | Customer demand orders with due dates |

**How it works:**
- Select any table from the sidebar dropdown
- View all records in a color-coded interactive grid
- Add new records via a form, delete records by selecting their ID
- Bulk import data via CSV upload — the system skips duplicates automatically

---

### 2. 📊 Inventory Position View
A time-phased projected inventory grid showing week-by-week stock levels per part per site — identical in concept to Maestro's workbook-style time-phased view.

**How it works:**
- Pulls On Hand, Scheduled Receipts, and Demand Orders from the DB
- Calculates running stock week by week:
  `Projected Stock = Previous Stock + Receipts Due − Demand Due`
- Displays results in a color-coded grid: 🔴 Negative, 🟡 Zero, 🟢 Positive
- Drill-down chart shows supply bars vs demand bars vs projected stock line for any selected part
- Heatmap gives a bird's-eye view of all parts at once
- Planning horizon is adjustable from 4 to 26 weeks

---

### 3. ⚖️ Supply vs Demand Balancing Engine
An exception-based planning engine that compares total supply against total demand for every part/site combination and surfaces issues a planner needs to act on.

**Exception Types Generated:**

| Exception | Trigger | Severity |
|---|---|---|
| SHORTAGE | Net position < 0 | High / Medium |
| EXCESS STOCK | Supply > 2× Demand | Low |
| LATE RECEIPT | Receipt status = Late | High |
| UNCONFIRMED RECEIPT | Pending receipt > 200 units | Low |

**How it works:**
- Computes `Total Supply = On Hand + Confirmed/Pending Receipts`
- Computes `Total Demand = Sum of Open Orders`
- Generates a prioritised exception list sorted by severity
- Displays KPI cards (shortage count, excess count, late count), grouped bar chart comparing supply vs demand, net position waterfall chart, and a filterable exception table with a donut breakdown

---

### 4. 📈 Demand Forecasting
Forecasts future demand per part using a **Weighted Moving Average with trend detection** — more recent weeks carry higher weight in the forecast.

**How it works:**
- Aggregates historical Demand Orders by week (Monday-snapped)
- Computes a weighted moving average over the last 6 weeks as the base forecast
- Detects trend direction (📈 Growing / 📉 Declining / ➡️ Stable) from week-over-week changes
- Projects forecast N weeks ahead with trend decay (trend effect reduces over time)
- Confidence bands widen the further into the future the forecast goes
- Planners can set **manual overrides** for any specific forecast week via the sidebar — shown as a separate purple adjusted line on the chart
- All-parts summary table shows trend direction across the entire part catalogue

---

### 5. 🔀 Scenario Planning — What-If Analysis
Lets planners clone the current live plan, apply adjustments, and compare outcomes side by side — without touching any real data in the database.

**Scenario Parameters:**

| Parameter | Effect |
|---|---|
| Demand Change % | Scales all open demand orders up or down |
| Supply Delay (days) | Pushes all scheduled receipt dates forward |
| On-Hand Adjustment | Adds or removes flat stock across all locations |
| Lead Time Factor | Multiplies all part lead times (e.g. 1.5 = 50% longer) |

**How it works:**
- Takes a snapshot of current DB data (on hand, receipts, orders)
- Applies scenario parameters to the snapshot in memory
- Re-runs the full balancing engine on the modified data
- Saves scenario name, parameters, and results as **JSONB in PostgreSQL** — persists across server restarts
- Compare tab shows: side-by-side grouped bar charts, delta chart (🟢 better / 🔴 worse), and a detailed comparison table with fill rate differences

---

## 🗂️ Project Structure

```
kinaxis-lite/
├── backend/
│   ├── main.py              # FastAPI app entry point
│   ├── database.py          # SQLAlchemy engine & session
│   ├── models/              # SQLAlchemy DB models (7 tables + scenario)
│   ├── schemas/             # Pydantic request/response schemas
│   ├── routers/             # CRUD + planning API endpoints
│   └── services/            # Business logic engines
│       ├── inventory_service.py   # Time-phased inventory engine
│       ├── balancing_engine.py    # Supply vs demand engine
│       ├── forecast_engine.py     # Demand forecasting engine
│       └── scenario_engine.py    # Scenario planning engine
├── frontend/
│   ├── app.py               # Streamlit home page
│   ├── api_client.py        # Centralised httpx API calls
│   └── pages/
│       ├── 1_Data_Model.py
│       ├── 2_Inventory_Position.py
│       ├── 3_Supply_Demand_Balancing.py
│       ├── 4_Demand_Forecasting.py
│       └── 5_Scenario_Planning.py
├── alembic/                 # Database migration scripts
├── seed_data.py             # Realistic demo data loader
├── requirements.txt
├── alembic.ini
└── .env
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit |
| Backend | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Charts | Plotly |
| Data Processing | Pandas, NumPy |
| API Client | httpx |

---

## 📄 License
MIT License — free to use and modify.