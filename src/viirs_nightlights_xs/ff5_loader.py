"""Ken French Fama-French 5-factor + Momentum loader.

Free, public CSV from Dartmouth Tuck:
  https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
Used for Layer D 5-component baseline regression (CLAUDE.md §1.20).
"""
from __future__ import annotations

import io
import logging
import zipfile
from pathlib import Path

import httpx
import pandas as pd
from tenacity import retry, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)

USER_AGENT = "viirs_nightlights_xs/0.1 (fawkes4700@gmail.com)"
FF5_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_5_Factors_2x3_CSV.zip"
MOM_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Momentum_Factor_CSV.zip"


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=2, max=20))
def _download(url: str) -> bytes:
    r = httpx.get(url, headers={"User-Agent": USER_AGENT}, timeout=60, follow_redirects=True)
    r.raise_for_status()
    return r.content


def _parse_ff_csv(raw: bytes, expected_cols: tuple[str, ...]) -> pd.DataFrame:
    """Parse Ken French CSV: monthly data section starts after header text, ends at annual section."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        csv_name = [n for n in z.namelist() if n.endswith(".CSV") or n.endswith(".csv")][0]
        with z.open(csv_name) as f:
            content = f.read().decode("latin-1")

    lines = content.split("\n")
    data_lines: list[str] = []
    # find first line where the first token is 6-digit YYYYMM
    started = False
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if started:
                break
            continue
        tokens = [t.strip() for t in stripped.split(",")]
        first = tokens[0]
        if not started:
            if first.isdigit() and len(first) == 6:  # YYYYMM
                # save header line above (last non-empty before)
                started = True
                data_lines.append(stripped)
        else:
            if first.isdigit() and len(first) == 6:
                data_lines.append(stripped)
            elif first.isdigit() and len(first) == 4:  # annual section starts
                break
            else:
                break

    df = pd.read_csv(io.StringIO("\n".join(data_lines)), header=None)
    # First col = YYYYMM, rest = factor returns in %
    n_factor_cols = len(df.columns) - 1
    df.columns = ["YYYYMM"] + [f"f{i}" for i in range(n_factor_cols)]
    df["YYYYMM"] = df["YYYYMM"].astype(str).str.strip()
    df = df[df["YYYYMM"].str.match(r"^\d{6}$")]
    df["month"] = pd.PeriodIndex(df["YYYYMM"], freq="M")
    df = df.drop(columns=["YYYYMM"])
    # Rename to expected
    if len(expected_cols) == n_factor_cols:
        df.columns = list(expected_cols) + ["month"]
    # Convert % to decimal
    for c in expected_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce") / 100.0
    return df[["month"] + list(expected_cols)]


def load_ff5(cache_dir: Path = Path("data/cache")) -> pd.DataFrame:
    """Load FF 5-factor monthly. Returns: month, Mkt_RF, SMB, HML, RMW, CMA, RF."""
    cache = cache_dir / "ff5_monthly.parquet"
    if cache.exists():
        return pd.read_parquet(cache)
    raw = _download(FF5_URL)
    df = _parse_ff_csv(raw, expected_cols=("Mkt_RF", "SMB", "HML", "RMW", "CMA", "RF"))
    cache.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(cache, compression="snappy")
    logger.info("FF5 cached: %d rows -> %s", len(df), cache)
    return df


def load_mom(cache_dir: Path = Path("data/cache")) -> pd.DataFrame:
    """Load FF Momentum factor monthly."""
    cache = cache_dir / "ff_mom_monthly.parquet"
    if cache.exists():
        return pd.read_parquet(cache)
    raw = _download(MOM_URL)
    df = _parse_ff_csv(raw, expected_cols=("MOM",))
    cache.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(cache, compression="snappy")
    logger.info("Momentum cached: %d rows -> %s", len(df), cache)
    return df


def merged_factors(cache_dir: Path = Path("data/cache")) -> pd.DataFrame:
    """Merged FF5 + Momentum monthly panel."""
    ff5 = load_ff5(cache_dir)
    mom = load_mom(cache_dir)
    return ff5.merge(mom, on="month", how="inner")
