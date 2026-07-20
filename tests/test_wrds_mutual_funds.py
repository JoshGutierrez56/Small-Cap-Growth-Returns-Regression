import numpy as np
import pandas as pd
import pytest

from wrds_mutual_funds import MutualFundRequest, build_cross_section, build_query


def test_mutual_fund_query_is_bounded():
    request = MutualFundRequest.create("2020-01-01", "2024-12-31")
    query = build_query(request)
    assert "crsp_q_mutualfunds.monthly_returns" in query
    assert "UPPER(header.lipper_class) = 'SCGE'" in query
    assert "2020-01-01" in query and "2024-12-31" in query


def test_invalid_objective_is_rejected():
    with pytest.raises(ValueError):
        MutualFundRequest.create("2020-01-01", "2024-12-31", objective="SCGE'; DROP")


def test_cross_section_uses_lagged_characteristics_and_keeps_dead_funds():
    dates = pd.date_range("2021-01-31", periods=36, freq="ME")
    rows = []
    for fundno in [1, 2]:
        for index, day in enumerate(dates):
            if fundno == 2 and index >= 34:
                break
            rows.append({
                "crsp_fundno": fundno,
                "caldt": day,
                "mret": 0.005 + fundno * 0.0001,
                "mtna": 100.0 + index,
                "exp_ratio": 0.01,
                "turn_ratio": 0.25,
                "first_offer_dt": "2015-01-31",
                "lipper_class": "SCGE",
            })
    panel = build_cross_section(pd.DataFrame(rows), "2023-12-31", min_return_months=30)
    assert set(panel["crsp_fundno"]) == {1, 2}
    assert np.isfinite(panel["sigma"]).all()
