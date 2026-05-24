"""Path 2 amendment: re-determine lookahead lock with post-2016 sample.

ORIGINAL data/lookahead_lock.json (git hash 310b1f75) preserved IMMUTABLE.
NEW data/lookahead_lock_v2_path2.json with post-2016 basis.
"""
from __future__ import annotations

import json
import logging
import subprocess
from pathlib import Path

import pandas as pd

from viirs_nightlights_xs.per_industry_loo import build_forward_returns
from viirs_nightlights_xs.signal_construction import (
    DECILE_CUTOFF_PCT, PRIMARY_HORIZON_MONTHS, per_industry_signal_sign,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)


def get_current_git_hash() -> str:
    r = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip()


def main() -> dict:
    light_panel = pd.read_parquet("data/cache/firm_month_lightz_panel_full.parquet")
    if not isinstance(light_panel["month"].iloc[0], pd.Period):
        light_panel["month"] = pd.PeriodIndex(light_panel["month"].astype(str), freq="M")
    monthly_ret = pd.read_parquet("data/cache/firm_equity_monthly_ret.parquet")
    forward = build_forward_returns(monthly_ret)
    if not isinstance(forward["month"].iloc[0], pd.Period):
        forward["month"] = pd.PeriodIndex(forward["month"].astype(str), freq="M")

    # Filter to post-2016
    cutoff = pd.Period("2016-01", freq="M")
    light_post = light_panel[light_panel["month"] >= cutoff]
    forward_post = forward[forward["month"] >= cutoff]
    logger.info("post-2016 sample: light_panel %d rows, forward %d rows", len(light_post), len(forward_post))

    sign_by_industry = per_industry_signal_sign(light_post, forward_post, "forward_ret_h5")
    logger.info("post-2016 per-industry signal direction: %s", sign_by_industry)

    git_hash = get_current_git_hash()
    spec = {
        "amendment": "Path 2 (2026-05-24): sample window = 2016-2025 mature VIIRS",
        "supersedes_basis_of": "data/lookahead_lock.json (git hash 310b1f75, sample 2012-2025)",
        "rationale": "VNP46A2 commissioning + hyperscaler pre-commercialization 2012-2015 excluded; CLAUDE.md §1.13 amended Path 2",
        "light_z_sign_direction_by_industry": sign_by_industry,
        "decile_cutoff_pct": DECILE_CUTOFF_PCT,
        "horizon_months": PRIMARY_HORIZON_MONTHS,
        "sample_window_start": "2016-01",
        "sample_window_end": "2025-12",
        "git_commit_hash_at_lock": git_hash,
        "locked_at_utc": pd.Timestamp.utcnow().isoformat(),
        "lock_basis": "POST-2016 sample LOO h5 horizon per-industry IC sign",
        "claude_md_ref": "§1.13 + §1.23 AMENDED Path 2; post-hoc verifiable via git log -p",
    }
    out_path = Path("data/lookahead_lock_v2_path2.json")
    out_path.write_text(json.dumps(spec, indent=2))
    logger.info("v2 lookahead lock saved -> %s (git_hash=%s)", out_path, git_hash)
    return spec


if __name__ == "__main__":
    main()
