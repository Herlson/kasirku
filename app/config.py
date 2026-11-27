"""Application configuration.

Values come from the environment (optionally via a local ``.env`` file), with
safe development defaults so a fresh clone runs without any setup.

Money is stored and calculated as integer Rupiah. Tax is expressed in basis
points (1% = 100 bp) so that the whole calculation stays in integers — see
BR-8 in the plan.
"""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# --- database ---------------------------------------------------------------

DB_PATH = Path(os.getenv("KASIRKU_DB") or (BASE_DIR / "kasirku.db"))
DATABASE_URL = f"sqlite:///{DB_PATH}"

# --- session ----------------------------------------------------------------

DEV_SECRET = "dev-only-insecure-key-change-me"
SECRET_KEY = os.getenv("SECRET_KEY") or DEV_SECRET
SESSION_COOKIE = "kasirku_session"
SESSION_MAX_AGE = 60 * 60 * 8  # 8 hours, one shift

# --- store identity (printed on the receipt) --------------------------------

STORE_NAME = os.getenv("STORE_NAME") or "Warung Berkah Jaya"
STORE_ADDRESS = os.getenv("STORE_ADDRESS") or "Jl. Merdeka No. 17, Bandung"
STORE_PHONE = os.getenv("STORE_PHONE") or "0812-0000-0000"

# --- pricing ----------------------------------------------------------------

# 0 = no tax, which matches how a warung actually operates.
TAX_BASIS_POINTS = int(os.getenv("TAX_BASIS_POINTS") or 0)


def load_dotenv_if_present() -> None:
    """Minimal .env loader — avoids a hard dependency on python-dotenv.

    Only sets variables that are not already present in the environment, so a
    real environment variable always wins over the file.
    """
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def secret_key_is_default() -> bool:
    return SECRET_KEY == DEV_SECRET