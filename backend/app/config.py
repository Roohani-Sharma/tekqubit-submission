import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
IMAGES_DIR = DATA_DIR / "images"
MODEL_PATH = DATA_DIR / "days_to_sell_model.joblib"
SYNTHETIC_INVENTORY_CSV = DATA_DIR / "synthetic_inventory.csv"
SYNTHETIC_HISTORICAL_CSV = DATA_DIR / "synthetic_historical_sales.csv"

DATABASE_URL = os.getenv(
    "LOTLENS_DATABASE_URL",
    f"sqlite:///{(BASE_DIR / 'lotlens.db').as_posix()}",
)

# Daily estimated holding cost per vehicle in USD (floorplan interest, insurance, lot depreciation)
DAILY_HOLDING_COST_USD = 42.0

# Reference year for vehicle age calculations
CURRENT_YEAR = 2026

# Optional LLM API key (prototype works 100% deterministically without any key)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

SYNTHETIC_DATA_NOTICE = (
    "Synthetic Demonstration Dataset: Vehicle records, market medians, and historical turn "
    "benchmarks are synthetically generated for MVP evaluation. Predictions are statistical "
    "estimates trained on synthetic historical records, not live dealership DMS feeds."
)

RISK_LEVELS = ("Low", "Medium", "High", "Critical")

DEALERSHIP_LOCATIONS = [
    "Metro North",
    "Westside Auto Mall",
    "Southpoint Motors",
    "Eastgate Pre-Owned",
]

VEHICLE_CATEGORIES = [
    "SUV",
    "Sedan",
    "Truck",
    "Compact",
    "Luxury",
    "Hybrid/EV",
]

TEAM_MEMBERS = [
    "Sarah Jenkins (Pricing Lead)",
    "Marcus Vance (Merchandising)",
    "Elena Rostova (Photo & Media)",
    "David Kim (Inventory Manager)",
    "Priya Patel (Used Car Director)",
]
