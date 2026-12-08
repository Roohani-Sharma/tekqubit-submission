import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_TEST_TMP_DIR = tempfile.TemporaryDirectory(prefix="lotlens_pytest_")
_TEST_TMP_PATH = Path(_TEST_TMP_DIR.name)

# Set LOTLENS_DATABASE_URL before importing app.database / app.main
os.environ["LOTLENS_DATABASE_URL"] = f"sqlite:///{(_TEST_TMP_PATH / 'lotlens_test.db').as_posix()}"

from app import config, data_generator, ml_pipeline  # noqa: E402
from app.database import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.routers import data as data_router  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def isolate_test_artifacts():
    """Keep pytest runs isolated from live lotlens.db and backend/data artifacts."""
    test_model = _TEST_TMP_PATH / "days_to_sell_model.joblib"
    test_inv_csv = _TEST_TMP_PATH / "synthetic_inventory.csv"
    test_hist_csv = _TEST_TMP_PATH / "synthetic_historical_sales.csv"

    orig_cfg_model = config.MODEL_PATH
    orig_ml_model = ml_pipeline.MODEL_PATH
    orig_dg_inv = data_generator.SYNTHETIC_INVENTORY_CSV
    orig_dg_hist = data_generator.SYNTHETIC_HISTORICAL_CSV
    orig_router_hist = data_router.SYNTHETIC_HISTORICAL_CSV

    config.MODEL_PATH = test_model
    ml_pipeline.MODEL_PATH = test_model
    data_generator.SYNTHETIC_INVENTORY_CSV = test_inv_csv
    data_generator.SYNTHETIC_HISTORICAL_CSV = test_hist_csv
    data_router.SYNTHETIC_HISTORICAL_CSV = test_hist_csv

    yield

    config.MODEL_PATH = orig_cfg_model
    ml_pipeline.MODEL_PATH = orig_ml_model
    data_generator.SYNTHETIC_INVENTORY_CSV = orig_dg_inv
    data_generator.SYNTHETIC_HISTORICAL_CSV = orig_dg_hist
    data_router.SYNTHETIC_HISTORICAL_CSV = orig_router_hist
    engine.dispose()
    _TEST_TMP_DIR.cleanup()


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client
