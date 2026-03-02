"""
Configuration for the vehicle valuation platform backend.

We start with simple defaults for local development.
Later, these values can come from environment variables.
"""

from pathlib import Path


# Base project paths
PROJECT_ROOT = Path(__file__).resolve().parents[2]
STORAGE_PATH = PROJECT_ROOT / "storage"
LOGS_PATH = STORAGE_PATH / "logs"
MOCK_DATA_PATH = PROJECT_ROOT / "data" / "mock"


# Application settings (local defaults)
APP_NAME = "Vehicle Valuation Platform"
APP_MODE = "development"  # later: development, pilot, production
USE_MOCK_DATA = True
DEFAULT_CURRENCY = "USD"
DEFAULT_CONFIDENCE_LEVEL = "unknown"


# Performance and behavior settings
SINGLE_EVALUATION_TIMEOUT_SECONDS = 30


def ensure_storage_paths() -> None:
    """
    Create required storage folders if they do not exist.
    """
    LOGS_PATH.mkdir(parents=True, exist_ok=True)
