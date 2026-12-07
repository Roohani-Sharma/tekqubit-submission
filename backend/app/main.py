from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import IMAGES_DIR, TEAM_MEMBERS
from .database import Base, SessionLocal, engine
from .routers import analytics, dashboard, data, recommendations, vehicles
from .seed import seed_database_if_empty


@asynccontextmanager
async def lifespan(app: FastAPI):
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database_if_empty(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="LotLens API",
    description="AI-Powered Used Vehicle Inventory Intelligence Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

IMAGES_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static/images", StaticFiles(directory=str(IMAGES_DIR)), name="vehicle_images")

app.include_router(dashboard.router)
app.include_router(vehicles.router)
app.include_router(recommendations.router)
app.include_router(analytics.router)
app.include_router(data.router)


@app.get("/api/health")
def health_check():
    return {"status": "ok", "service": "LotLens API"}


@app.get("/api/team")
def list_team_members():
    return {"team_members": TEAM_MEMBERS}
