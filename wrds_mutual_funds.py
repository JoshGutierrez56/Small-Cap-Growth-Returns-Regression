"""WRDS CRSP mutual-fund adapter with a normalized regression contract."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd


PROFILES = {
    "quarterly": "crsp_q_mutualfunds",
    "annual": "crsp_a_mutualfunds",
    "legacy": "crsp_mf",
}
REQUIRED_TABLES = ("monthly_returns", "fund_summary", "fund_hdr")


@dataclass(frozen=True)
class MutualFundRequest:
    start: date
    end: date
    profile: str = "quarterly"
    objective: str = "SCGE"

    @classmethod
    def create(
        cls,
        start: str | date,
        end: str | date,
        profile: str = "quarterly",
        objective: str = "SCGE",
    ) -> "MutualFundRequest":
        start_date = pd.Timestamp(start).date()
        end_date = pd.Timestamp(end).date()
        if start_date > end_date:
            raise ValueError("start must not be after end")
        if (end_date - start_date).days > 365 * 40:
            raise ValueError("request window is capped at 40 years")
        if profile not in PROFILES:
            raise ValueError(f"unsupported mutual-fund profile: {profile}")
        objective = str(objective).strip().upper()
        if not objective.isalnum() or len(objective) > 12:
            raise ValueError("objective must be a short alphanumeric code")
        return cls(start_date, end_date, profile, objective)


def build_query(request: MutualFundRequest) -> str:
    library = PROFILES[request.profile]
    return f"""
        SELECT returns.crsp_fundno,
               returns.caldt,
               returns.mret,
               summary.mtna,
               summary.exp_ratio,
               summary.turn_ratio,
               header.first_offer_dt,
               header.lipper_class
        FROM {library}.monthly_returns AS returns
        LEFT JOIN {library}.fund_summary AS summary
          ON returns.crsp_fundno = summary.crsp_fundno
         AND returns.caldt = summary.caldt
        LEFT JOIN {library}.fund_hdr AS header
          ON returns.crsp_fundno = header.crsp_fundno
        WHERE returns.caldt BETWEEN '{request.start.isoformat()}'
                                 AND '{request.end.isoformat()}'
          AND UPPER(header.lipper_class) = '{request.objective}'
        ORDER BY returns.crsp_fundno, returns.caldt
    """.strip()


def normalize_monthly_rows(rows: pd.DataFrame) -> pd.DataFrame:
    required = {
        "crsp_fundno", "caldt", "mret", "mtna", "exp_ratio",
        "turn_ratio", "first_offer_dt", "lipper_class",
    }
    missing = required.difference(rows.columns)
    if missing:
        raise ValueError(f"mutual-fund rows missing columns: {sorted(missing)}")
    frame = rows.loc[:, sorted(required)].copy()
    frame["caldt"] = pd.to_datetime(frame["caldt"], errors="raise")
    frame["first_offer_dt"] = pd.to_datetime(frame["first_offer_dt"], errors="coerce")
    for column in ["mret", "mtna", "exp_ratio", "turn_ratio"]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.dropna(subset=["crsp_fundno", "caldt", "mret"])
    if frame.duplicated(["crsp_fundno", "caldt"]).any():
        raise ValueError("duplicate CRSP fund/month rows")
    return frame.sort_values(["crsp_fundno", "caldt"]).reset_index(drop=True)


def build_cross_section(
    rows: pd.DataFrame,
    as_of: str | date,
    lookback_months: int = 36,
    min_return_months: int = 30,
) -> pd.DataFrame:
    """Create the legacy regression columns from a point-in-time fund panel."""
    frame = normalize_monthly_rows(rows)
    cutoff = pd.Timestamp(as_of)
    start = cutoff - pd.DateOffset(months=lookback_months)
    history = frame[(frame["caldt"] <= cutoff) & (frame["caldt"] > start)].copy()
    results = []
    for fundno, group in history.groupby("crsp_fundno"):
        group = group.sort_values("caldt")
        returns = group["mret"].dropna()
        if len(returns) < min_return_months:
            continue
        characteristics = group[group["caldt"] < cutoff].dropna(subset=["mtna"]).tail(1)
        if characteristics.empty or float(characteristics.iloc[0]["mtna"]) <= 0:
            continue
        row = characteristics.iloc[0]
        logtna = float(np.log(row["mtna"]))
        age_me = (
            (cutoff.to_period("M") - row["first_offer_dt"].to_period("M")).n
            if pd.notna(row["first_offer_dt"]) else np.nan
        )
        results.append({
            "crsp_fundno": fundno,
            "ret_3y": float((1.0 + returns).prod() - 1.0),
            "logtna": logtna,
            "size_sq": logtna ** 2,
            "exp_ratio": row["exp_ratio"],
            "turn_ratio": row["turn_ratio"],
            "age_me": age_me,
            "sigma": float(returns.std(ddof=1) * np.sqrt(12.0)),
            "lipper_class": row["lipper_class"],
        })
    output = pd.DataFrame(results)
    if output.empty:
        raise ValueError("no funds satisfy the declared history requirements")
    return output


def connect_wrds():
    try:
        import wrds
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Install requirements-live.txt before using WRDS") from exc
    return wrds.Connection(verbose=False)


def fetch_monthly_rows(request: MutualFundRequest, connection=None) -> pd.DataFrame:
    owned = connection is None
    db = connection or connect_wrds()
    try:
        return normalize_monthly_rows(db.raw_sql(build_query(request), date_cols=["caldt", "first_offer_dt"]))
    finally:
        if owned and hasattr(db, "close"):
            db.close()
