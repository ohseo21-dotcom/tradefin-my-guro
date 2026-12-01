"""실습 A 피처에 2026-08-31 기준 연체·30일 뉴스 피처를 결합한다."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
BASE_CSV = ROOT / "workbench/day2/outputs/d2_buyers_clean.csv"
SOURCE_XLSX = ROOT / "data/checkpoints/d2_start.xlsx"
NEWS_CSV = ROOT / "data/checkpoints/d2_news.csv"
SCORES_JSONL = ROOT / "workbench/day2/outputs/news_scored.jsonl"
OUT_CSV = ROOT / "workbench/day2/outputs/d2_end_features.csv"

AS_OF = pd.Timestamp("2026-08-31")
WINDOW_START = pd.Timestamp("2026-08-01")
NO_NEWS_SCORE = 5
OVERDUE_CCY = {
    "USD": ("USD", 1),
    "EUR": ("EUR", 1),
    "CNY": ("CNY", 1),
    "JPY": ("JPY100", 100),
}
NEWS_FEATURES = [
    "overdue_usd",
    "cum_dpd_days",
    "news_cnt_30d",
    "news_sent_0_10_30d",
    "news_sent_min_30d",
    "news_risk_30d",
    "no_news_flag",
]


def main() -> None:
    base = pd.read_csv(BASE_CSV, encoding="utf-8-sig")
    if base["buyer_id"].duplicated().any():
        raise ValueError("실습 A 출력에 중복 buyer_id가 있습니다.")

    raw = pd.read_excel(SOURCE_XLSX, sheet_name="buyer_features_raw")
    raw["ref_date"] = pd.to_datetime(raw["ref_date"], errors="raise")
    raw = raw.loc[raw["ref_date"].dt.normalize() == AS_OF].copy()
    if raw["buyer_id"].duplicated().any():
        raise ValueError("기준일 buyer_features_raw에 중복 buyer_id가 있습니다.")

    base_ids = set(base["buyer_id"])
    raw_ids = set(raw["buyer_id"])
    if base_ids != raw_ids:
        raise ValueError(
            "실습 A와 기준일 buyer_features_raw의 buyer_id가 일치하지 않습니다. "
            f"A만 있음={sorted(base_ids - raw_ids)}, 원본만 있음={sorted(raw_ids - base_ids)}"
        )

    fx = pd.read_excel(SOURCE_XLSX, sheet_name="fx_at_ref")
    fx["ref_date"] = pd.to_datetime(fx["ref_date"], errors="raise")
    fx = fx.loc[fx["ref_date"].dt.normalize() == AS_OF].set_index("ccy")
    if not fx.index.is_unique:
        raise ValueError("기준일 fx_at_ref에 중복 통화가 있습니다.")
    missing_fx = sorted(
        {code for code, _ in OVERDUE_CCY.values()} - set(fx.index)
    )
    if missing_fx:
        raise ValueError(f"기준일 환율이 없습니다: {missing_fx}")

    usd_krw = float(fx.loc["USD", "krw_close"])
    usd_factor = {
        currency: float(fx.loc[rate_code, "krw_close"]) / units / usd_krw
        for currency, (rate_code, units) in OVERDUE_CCY.items()
    }
    unknown_ccy = sorted(set(raw["overdue_ccy"].dropna()) - set(usd_factor))
    if unknown_ccy or raw["overdue_ccy"].isna().any():
        raise ValueError(f"overdue_ccy가 없거나 매핑되지 않았습니다: {unknown_ccy}")
    raw["overdue_usd"] = (
        pd.to_numeric(raw["overdue_amount"], errors="raise")
        * raw["overdue_ccy"].map(usd_factor)
    ).round(2)
    overdue_features = raw[["buyer_id", "overdue_usd", "cum_dpd_days"]].copy()

    news = pd.read_csv(NEWS_CSV, encoding="utf-8-sig")
    news["date"] = pd.to_datetime(news["date"], errors="raise")
    window_news = news.loc[
        (news["date"] > WINDOW_START) & (news["date"] <= AS_OF)
    ].copy()

    september_ids = set(
        news.loc[
            news["date"].between(
                pd.Timestamp("2026-09-01"), pd.Timestamp("2026-09-30")
            ),
            "news_id",
        ]
    )
    september_included = len(september_ids.intersection(window_news["news_id"]))
    assert september_included == 0, (
        f"9월 기사가 집계 창에 포함됐습니다: {september_included}건"
    )

    score_rows = [
        json.loads(line)
        for line in SCORES_JSONL.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    scores = pd.DataFrame(score_rows)
    if scores["news_id"].duplicated().any():
        raise ValueError("news_scored.jsonl에 중복 news_id가 있습니다.")
    window_scored = window_news.merge(
        scores[["news_id", "news_sent_0_10"]],
        on="news_id",
        how="left",
        validate="one_to_one",
    )
    missing_scores = window_scored.loc[
        window_scored["news_sent_0_10"].isna(), "news_id"
    ].tolist()
    if missing_scores:
        raise ValueError(f"창 안의 뉴스 점수가 없습니다: {missing_scores}")

    news_features = (
        window_scored.groupby("buyer_id", as_index=False)
        .agg(
            news_cnt_30d=("news_id", "size"),
            news_sent_0_10_30d=("news_sent_0_10", "mean"),
            news_sent_min_30d=("news_sent_0_10", "min"),
        )
    )

    out = base.merge(
        overdue_features, on="buyer_id", how="left", validate="one_to_one", sort=False
    ).merge(news_features, on="buyer_id", how="left", validate="one_to_one", sort=False)
    no_news = out["news_cnt_30d"].isna()
    out["news_cnt_30d"] = out["news_cnt_30d"].fillna(0).astype(int)
    out["news_sent_0_10_30d"] = out["news_sent_0_10_30d"].fillna(NO_NEWS_SCORE)
    out["news_risk_30d"] = 10 - out["news_sent_0_10_30d"]
    out["no_news_flag"] = no_news.astype(int)

    base_features = [column for column in base.columns if column != "late_30d"]
    output_columns = base_features + NEWS_FEATURES + ["late_30d"]
    out = out[output_columns]

    if out.shape != (150, 32):
        raise ValueError(f"결과 크기가 150행 × 32열이 아닙니다: {out.shape}")
    if out["buyer_id"].duplicated().any():
        raise ValueError("결과에 중복 buyer_id가 있습니다.")
    if out[["overdue_usd", "cum_dpd_days"]].isna().any().any():
        raise ValueError("기준일 원본 피처가 결과에서 누락됐습니다.")
    if list(out.columns[:1]) != ["buyer_id"] or out.columns[-1] != "late_30d":
        raise ValueError("결과 열 순서가 올바르지 않습니다.")

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

    print(f"9월 기사 집계 포함: {september_included}건")
    print(f"결과 행 수: {len(out)} (기대값 150) — 통과")
    print(f"중복 buyer_id: {int(out['buyer_id'].duplicated().sum())} — 통과")
    print(
        f"뉴스 창 ({WINDOW_START.date()}, {AS_OF.date()}]: "
        f"{len(window_news)}건, 뉴스 보유 바이어 {len(news_features)}명"
    )
    print(f"저장: {OUT_CSV.relative_to(ROOT)} ({out.shape[0]}행 × {out.shape[1]}열)")


if __name__ == "__main__":
    main()
