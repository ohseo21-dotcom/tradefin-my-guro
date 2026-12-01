"""2일차: buyers 정제 결과 검증 — scripts/clean_buyers.py 출력.

실행: uv run pytest workbench/day2/tests -q
"""

from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
CLEAN = ROOT / "workbench/day2/outputs/d2_buyers_clean.csv"


@pytest.fixture(scope="module")
def df() -> pd.DataFrame:
    assert CLEAN.exists(), "먼저 uv run python scripts/clean_buyers.py 를 실행하세요"
    return pd.read_csv(CLEAN, encoding="utf-8-sig")


def test_row_count(df):
    assert len(df) == 150


def test_buyer_id_unique(df):
    assert df.columns[0] == "buyer_id"
    assert df["buyer_id"].notna().all()
    assert df["buyer_id"].is_unique


def test_currency_four_codes(df):
    assert set(df["ccy_clean"]) == {"USD", "EUR", "JPY", "CNY"}
    assert df["ccy_clean"].notna().all()


@pytest.mark.parametrize("col", ["amt_num", "ar_balance_usd"])
def test_amount_non_negative(df, col):
    assert df[col].notna().all(), f"{col}에 빈칸"
    assert (df[col] >= 0).all(), f"{col}에 음수: {df.loc[df[col] < 0, 'buyer_id'].tolist()}"


def test_b072_unit_flag(df):
    row = df.set_index("buyer_id").loc["B072"]
    assert row["unit_flag"] == 1
    assert row["amt_num"] == pytest.approx(8320)  # 8,320,000 ÷ 1,000
    assert df.loc[df["buyer_id"] != "B072", "unit_flag"].eq(0).all()
