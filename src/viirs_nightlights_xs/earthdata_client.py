"""NASA Earthdata + Black Marble VNP46A2 client.

Uses earthaccess (https://earthaccess.readthedocs.io/) for OAuth handshake +
LAADS DAAC granule search. Direct HTTP download fallback available.
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import load_dotenv

logger = logging.getLogger(__name__)


def ensure_earthdata_env() -> None:
    """Load .env and propagate Earthdata creds to environment for earthaccess."""
    load_dotenv()
    u = os.getenv("EARTHDATA_USERNAME")
    p = os.getenv("EARTHDATA_PASSWORD")
    if not u or not p:
        raise RuntimeError("EARTHDATA_USERNAME / EARTHDATA_PASSWORD missing in .env")
    os.environ["EARTHDATA_USERNAME"] = u
    os.environ["EARTHDATA_PASSWORD"] = p


def login():
    """Authenticate with NASA Earthdata. Returns earthaccess Auth object."""
    ensure_earthdata_env()
    import earthaccess
    auth = earthaccess.login(strategy="environment", persist=False)
    if not auth.authenticated:
        raise RuntimeError("Earthdata authentication failed")
    return auth


def search_vnp46a2(
    start: str,
    end: str,
    bbox: tuple[float, float, float, float],  # (west, south, east, north)
    count: int = 100,
):
    """Search VNP46A2 granules in temporal + spatial bbox."""
    import earthaccess
    return earthaccess.search_data(
        short_name="VNP46A2",
        temporal=(start, end),
        bounding_box=bbox,
        count=count,
    )


def download_granules(granules, out_dir: Path) -> list[Path]:
    """Download granules to out_dir. Returns list of downloaded Path objects."""
    import earthaccess
    out_dir.mkdir(parents=True, exist_ok=True)
    files = earthaccess.download(granules, str(out_dir))
    return [Path(f) for f in files]
