import pandas as pd

from src.eda.insights import month_of_year_share
from src.eda.plots import monthly_counts


def daily(start, end):
    return pd.DataFrame({"ngay_dang_tai": pd.date_range(start, end, freq="D") + pd.Timedelta(hours=9)})


def test_incomplete_first_and_last_months_are_left_out():
    m = monthly_counts(daily("2024-02-27", "2026-10-02"))
    assert (m.index[0], m.index[-1]) == (pd.Timestamp("2024-03-01"), pd.Timestamp("2026-09-01"))
    assert len(monthly_counts(daily("2024-03-01", "2024-04-30"))) == 2   # exact month boundaries are complete


def test_months_occurring_more_often_do_not_look_busier():
    """One package a day: every calendar month must get about 1/12 although March-September occur three times."""
    share = month_of_year_share(daily("2024-02-27", "2026-10-02"))
    assert len(share) == 12 and abs(share.sum() - 1) < 1e-9
    assert share.between(0.075, 0.086).all()


def test_no_seasonality_from_less_than_a_year():
    assert month_of_year_share(daily("2024-03-01", "2024-08-31")).empty
