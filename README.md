**GitHub Repository:** https://github.com/Roohani-Sharma/tekqubit-submission  
**Team:** Shivani Bhati (`@ShivaniiiBhati`) & Roohani Sharma (`@Roohani-Sharma`)
# LotLens — AI-Powered Used Vehicle Inventory Intelligence Platform

LotLens helps automobile dealerships understand **why** used vehicles are not selling—going beyond simple "days on lot" counters to predict expected turn times, flag aging anomalies, inspect pricing/listing/OpenCV photo/market signals, generate evidence-backed explanations, and manage human-approved interventions.

> **Core Principle:** The model finds the signal. Logic validates it. AI explains it. A human decides.
> LotLens is a **decision-support platform** and never automatically changes vehicle prices or publishes listings.

---

## Architecture

- **Frontend (`frontend/`)**: React 18, TypeScript, Tailwind CSS, Recharts, Lucide React (Vite).
- **Backend (`backend/`)**: Python 3.12, FastAPI, Pydantic, SQLAlchemy (SQLite MVP, PostgreSQL-migration-ready schema), Pandas, Scikit-learn, OpenCV (`opencv-python-headless`).
- **ML & Investigation Pipeline**:
  - **Leakage-Free Turn Prediction**: A Scikit-learn `GradientBoostingRegressor` pipeline trained exclusively on a separate synthetic historical sales dataset (`synthetic_historical_sales.csv`, 240 records) with an 80/20 train/test split. Evaluated via MAE, RMSE, and R² on the unseen test split. `days_in_inventory` is never used as a prediction feature.
  - **Rule-Based Anomaly Detection**: Compares actual `days_in_inventory` against predicted turn days using transparent thresholds (`Low`, `Medium`, `High`, `Critical`).
  - **OpenCV Photo Quality Analysis**: Measures mean grayscale brightness (`cv2.cvtColor`), Laplacian blur variance (`cv2.Laplacian`), and photo count directly from stored vehicle JPEG images.
  - **Evidence-Backed AI Explanation Engine**: Dynamically synthesizes contributing signals, distinguishes direct telemetry from statistical estimates (`± MAE` uncertainty bounds), avoids causal overclaims, and prioritizes next steps without requiring external LLM API keys.

---

## Setup & Execution

### 1. Backend (FastAPI + SQLite + ML Pipeline)

```powershell
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

On first startup, the backend automatically:
1. Generates 240 synthetic historical sales records and 160 synthetic active lot vehicles (`backend/data/synthetic_inventory.csv`).
2. Renders synthetic dealership vehicle photographs (`backend/data/images/*.jpg`) and runs OpenCV brightness/blur telemetry.
3. Trains and evaluates the Scikit-learn `GradientBoostingRegressor` on the 80/20 historical split.
4. Seeds `backend/lotlens.db` (SQLite) with scored inventory, image telemetry, and initial manager recommendations.

Run backend tests:
```powershell
cd backend
pytest -v
```

### 2. Frontend (React + TypeScript + Tailwind)

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser. Vite proxies `/api/*` and `/static/*` to `http://127.0.0.1:8000`.

To build for production:
```powershell
cd frontend
npm run build
```

---

## Sample Vehicle Investigation Scenarios

1. **`INV-1024` — 2022 Toyota RAV4 XLE AWD (Metro North)**
   - **Situation**: 43 days in inventory vs ~23–25 predicted days.
   - **Detected Signals**: Priced **+8.0%** above comparable market median; **2 missing specifications**; **low-brightness photographs** flagged by OpenCV (`brightness < 85/255`).
   - **Recommended Priority**: Review pricing and verify missing specs before scheduling a daylight photo reshoot.

2. **`INV-1007` — 2021 BMW 330i xDrive (Westside Auto Mall)**
   - **Situation**: Critical aging (`64 days` on lot).
   - **Detected Signals**: Priced **+11.5%** above comparable market median; 3 missing specification fields + brief 34-word description; OpenCV detects both **low brightness** and **motion blur** across frames.
   - **Recommended Priority**: Urgent pricing review, listing enrichment, and full photo reshoot.

3. **`INV-1042` — 2022 Ford F-150 XLT SuperCrew (Southpoint Motors)**
   - **Situation**: Competitively priced (`-1.2%` below market median), yet aging at `46 days`.
   - **Demonstrates LotLens Value**: Pricing is *not* the bottleneck—investigation isolates **4 missing specification fields**, a **26-word description**, and only **3 blurry photographs**.

4. **`INV-1088` — 2024 Toyota Prius XLE (Eastgate Pre-Owned)**
   - **Situation**: Healthy baseline (`11 days` on lot, Low risk).
   - **Detected Signals**: Competitive `-2.5%` price position, 100% listing completeness, and 10 sharp, well-lit photographs.

---

## Synthetic Data & Limitations Notice

All vehicle listings, comparable medians, photographs, and historical days-to-sell benchmarks in this MVP are **synthetically generated** for demonstration purposes (Tek-Qubit Women of Impact 2026). Predicted selling windows are statistical estimates with reported holdout MAE uncertainty rather than guarantees.
