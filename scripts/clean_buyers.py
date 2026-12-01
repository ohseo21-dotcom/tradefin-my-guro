"""2일차: buyers 시트 정제 — workbench/day2/rules/정제규칙.md 1–7칸 구현.

실행: uv run python scripts/clean_buyers.py
입력(읽기만): data/checkpoints/d2_start.xlsx (buyers · fx_at_ref), workbench/day2/data/fx_krw_daily.csv
출력: workbench/day2/outputs/d2_buyers_clean.csv, workbench/day2/outputs/dq_report.md
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/checkpoints/d2_start.xlsx"
FX_DAILY = ROOT / "workbench/day2/data/fx_krw_daily.csv"
OUT_DIR = ROOT / "workbench/day2/outputs"
OUT_CSV = OUT_DIR / "d2_buyers_clean.csv"
OUT_MD = OUT_DIR / "dq_report.md"

ASOF = pd.Timestamp("2026-08-31")

# 1칸: 통화 표기 → 표준 코드 (대문자·공백 제거 후 매핑)
CCY_MAP = {"USD": "USD", "US$": "USD", "EUR": "EUR", "EURO": "EUR",
           "JPY": "JPY", "YEN": "JPY", "CNY": "CNY", "RMB": "CNY"}
# 환율표의 통화 코드와 1단위당 금액 배수(엔화는 100엔 단위)
FX_CODE = {"USD": ("USD", 1), "EUR": ("EUR", 1), "CNY": ("CNY", 1), "JPY": ("JPY100", 100)}
FX_DAILY_COL = {"USD": "usd_krw", "EUR": "eur_krw", "CNY": "cny_krw", "JPY": "jpy100_krw"}

AMOUNT_COLS = ["ar_balance", "ar_current", "ar_1_30", "ar_31_60", "ar_61_90", "ar_91p"]
FIN_MISSING_COLS = ["current_assets", "current_liabilities", "total_liabilities", "equity", "revenue"]
RATIO_COLS = ["current_ratio", "debt_to_equity", "dso_buyer", "op_margin"]

OUT_COLS = [
    "buyer_id", "payment_method", "ccy_clean", "amt_num", "ar_balance_usd",
    "pct_current", "pct_ar_31p", "pct_91plus", "max_dpd", "avg_days_late",
    "late_ratio", "dpd_trend", "dispute_ratio", "current_ratio", "debt_to_equity",
    "dso_buyer", "op_margin", "fin_missing", "neg_equity", "country_risk",
    "crc_unclassified", "unit_flag", "fx_chg_30d", "fx_chg_30d_lag30", "late_30d",
]


# ---------- 2칸: 숫자 변환 ----------
def to_number(v):
    """공백·콤마·통화문자 제거, k → ×1,000. 변환 불가면 ValueError."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return np.nan
    if isinstance(v, (int, float, np.integer, np.floating)):
        return float(v)
    s = str(v).strip().replace(",", "")
    mult = 1.0
    if re.search(r"\d\s*[kK]$", s):
        mult, s = 1000.0, s[:-1]
    s = re.sub(r"[A-Za-z$]", "", s).strip()
    if not re.fullmatch(r"-?\d+(\.\d+)?", s):
        raise ValueError(f"숫자로 바꿀 수 없는 값: {v!r}")
    return float(s) * mult


def safe_div(a, b):
    a, b = a.astype(float), b.astype(float)
    return a.where(b != 0) / b.where(b != 0)


def lag_rate(fx: pd.DataFrame, days_ago: int) -> pd.Series:
    """기준일에서 달력일 days_ago 전 환율(휴일이면 직전 영업일)."""
    target = ASOF - pd.Timedelta(days=days_ago)
    row = fx[fx["date"] <= target].iloc[-1]
    return row, target


def main() -> None:
    raw = pd.read_excel(SRC, "buyers", dtype=object)
    fx_ref = pd.read_excel(SRC, "fx_at_ref")
    fx_ref = fx_ref[pd.to_datetime(fx_ref["ref_date"]) == ASOF].set_index("ccy")
    fx_daily = pd.read_csv(FX_DAILY, parse_dates=["date"]).sort_values("date")

    df = raw.copy()
    log: list[str] = []

    # 1칸: 통화
    key = df["currency"].astype(str).str.strip().str.upper()
    df["ccy_clean"] = key.map(CCY_MAP)
    if df["ccy_clean"].isna().any():
        raise ValueError(f"매핑되지 않은 통화: {sorted(key[df['ccy_clean'].isna()].unique())}")

    # 2칸: 숫자 변환
    for c in AMOUNT_COLS:
        df[c] = df[c].map(to_number)

    # 7칸(환산): 기준일 환율 → USD
    usd_krw = fx_ref.loc["USD", "krw_close"]
    def to_usd_factor(ccy):
        code, per = FX_CODE[ccy]
        return fx_ref.loc[code, "krw_close"] / per / usd_krw
    df["usd_factor"] = df["ccy_clean"].map(to_usd_factor)

    # 4칸: 단위 의심 — USD 환산 잔액 > 한도 × 10 → unit_flag=1, ÷1,000
    bal_usd_before = df["ar_balance"] * df["usd_factor"]
    df["unit_flag"] = (bal_usd_before > df["credit_limit_usd"].astype(float) * 10).astype(int)
    df.loc[df["unit_flag"] == 1, "ar_balance"] = df.loc[df["unit_flag"] == 1, "ar_balance"] / 1000
    df["amt_num"] = df["ar_balance"]
    df["ar_balance_usd"] = (df["amt_num"] * df["usd_factor"]).round(2)

    # 연령 구성비(잔액 0이면 0)
    bal = df["amt_num"]
    df["pct_current"] = safe_div(df["ar_current"], bal).fillna(0)
    df["pct_ar_31p"] = safe_div(df["ar_31_60"] + df["ar_61_90"] + df["ar_91p"], bal).fillna(0)
    df["pct_91plus"] = safe_div(df["ar_91p"], bal).fillna(0)

    # 연체·거래 행태
    inv = df["invoices_12m"].astype(float)
    # 사전: '지연 건 없으면 0' → 거래 0건(빈칸)은 0
    df["avg_days_late"] = df["avg_days_late_12m"].astype(float).where(inv > 0, 0.0)
    df["late_ratio"] = safe_div(df["late_invoices_12m"], inv).fillna(0)
    df["dispute_ratio"] = safe_div(df["dispute_cnt_12m"], inv).fillna(0)
    df["dpd_trend"] = df["avg_dpd_last3m"].astype(float) - df["avg_dpd_prev3m"].astype(float)

    # 3칸 · 5칸: 재무 비율 · 결측 · 자본잠식
    fin = df[FIN_MISSING_COLS + ["accounts_receivable", "operating_income"]].astype(float)
    df["fin_missing"] = fin[FIN_MISSING_COLS].isna().any(axis=1).astype(int)
    df["neg_equity"] = (fin["equity"] <= 0).astype(int)  # 빈칸은 False → 0
    df["current_ratio"] = safe_div(fin["current_assets"], fin["current_liabilities"])
    df["debt_to_equity"] = safe_div(fin["total_liabilities"], fin["equity"])
    df.loc[df["neg_equity"] == 1, "debt_to_equity"] = np.nan
    df["dso_buyer"] = safe_div(fin["accounts_receivable"], fin["revenue"]) * 365
    df["op_margin"] = safe_div(fin["operating_income"], fin["revenue"])

    medians, filled = {}, {}
    for c in RATIO_COLS:
        medians[c] = df[c].median()  # 대체 전 150행 기준(빈칸 제외)
        target = df[c].isna()
        if c == "debt_to_equity":
            target &= df["neg_equity"] == 0  # 자본잠식 빈칸은 그대로
        filled[c] = int(target.sum())
        df.loc[target, c] = medians[c]

    # 6칸: 국가위험
    crc = pd.to_numeric(df["oecd_crc"].replace({"-": np.nan, "": np.nan}), errors="coerce")
    df["crc_unclassified"] = crc.isna().astype(int)
    df["country_risk"] = crc.fillna(0).astype(int)

    # 7칸: 환율 변화
    df["fx_chg_30d"] = df["ccy_clean"].map(lambda c: fx_ref.loc[FX_CODE[c][0], "chg_30d"])
    r30, t30 = lag_rate(fx_daily, 30)
    r60, t60 = lag_rate(fx_daily, 60)
    lag = {c: r30[col] / r60[col] - 1 for c, col in FX_DAILY_COL.items()}
    df["fx_chg_30d_lag30"] = df["ccy_clean"].map(lag).round(4)

    out = df[OUT_COLS].copy()
    assert len(out) == 150 and out.columns[0] == "buyer_id" and out.columns[-1] == "late_30d"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

    # ---------- 전·후 비교 보고서 ----------
    def n_str(s):
        return int(s.map(lambda v: isinstance(v, str)).sum())

    L = []
    L.append("# 데이터 품질 보고서 — buyers 정제 전·후\n")
    L.append(f"- 입력: `data/checkpoints/d2_start.xlsx` / `buyers` ({len(raw)}행 × {raw.shape[1]}열), 읽기만 함")
    L.append(f"- 출력: `workbench/day2/outputs/d2_buyers_clean.csv` ({len(out)}행 × {out.shape[1]}열)")
    L.append("- 규칙: `workbench/day2/rules/정제규칙.md` 1–7칸 · 코드: `scripts/clean_buyers.py`")
    L.append(f"- 기준일 {ASOF.date()} · 환산 USD/KRW {usd_krw}\n")

    L.append("## 1. 통화 표기")
    L.append("| 원래 표기 | 건수 | 정제 후 |\n|---|---|---|")
    for k, v in raw["currency"].value_counts().items():
        L.append(f"| `{k}` | {v} | {CCY_MAP[str(k).strip().upper()]} |")
    L.append(f"\n정제 전 {raw['currency'].nunique()}종 → 정제 후 {out['ccy_clean'].nunique()}종 "
             f"({', '.join(f'{k} {v}' for k, v in out['ccy_clean'].value_counts().items())})\n")

    L.append("## 2. 숫자 변환 (문자 셀 수)")
    L.append("| 열 | 정제 전 문자 셀 | 정제 후 문자 셀 |\n|---|---|---|")
    for c in ["ar_balance", "ar_current", "ar_1_30", "oecd_crc"]:
        L.append(f"| {c} | {n_str(raw[c])} | 0 |")
    L.append("")

    L.append("## 3. 결측 · 재무 비율")
    L.append(f"- `fin_missing`=1: {int(out['fin_missing'].sum())}행")
    L.append("\n| 비율 열 | 대체 전 빈칸 | 대체 중위수 | 채운 칸 | 정제 후 빈칸 |\n|---|---|---|---|---|")
    for c in RATIO_COLS:
        before = filled[c] + int(out[c].isna().sum())
        L.append(f"| {c} | {before} | {medians[c]:.4f} | {filled[c]} | {int(out[c].isna().sum())} |")
    L.append("\n중위수 = 비율 계산 직후(대체 전) 150행 중 빈칸을 뺀 값의 중위수. 정제 후 남은 `debt_to_equity` 빈칸은 자본잠식 행입니다.\n")

    L.append("## 4. 단위 의심 (`unit_flag`)")
    L.append("| buyer_id | 통화 | 원래 잔액 | USD 환산(보정 전) | 한도×10 | 보정 후 잔액 | 보정 후 USD |\n|---|---|---|---|---|---|---|")
    for i in df.index[df["unit_flag"] == 1]:
        L.append(f"| {df.at[i,'buyer_id']} | {df.at[i,'ccy_clean']} | {raw.at[i,'ar_balance']} | "
                 f"{bal_usd_before[i]:,.0f} | {float(df.at[i,'credit_limit_usd'])*10:,.0f} | "
                 f"{df.at[i,'amt_num']:,.0f} | {df.at[i,'ar_balance_usd']:,.2f} |")
    aging = df[AMOUNT_COLS[1:]].sum(axis=1)
    mism = df.index[(aging - df["amt_num"]).abs() > 0.5]
    L.append(f"\n정제 후 연령별 잔액 합계 ≠ 잔액: {len(mism)}행 "
             + (", ".join(f"{df.at[i,'buyer_id']}(차이 {df.at[i,'amt_num']-aging[i]:+,.0f})" for i in mism) or "없음") + "\n")

    L.append("## 5. 자본잠식 (`neg_equity`)")
    L.append("| buyer_id | 자기자본 | debt_to_equity |\n|---|---|---|")
    for i in df.index[df["neg_equity"] == 1]:
        L.append(f"| {df.at[i,'buyer_id']} | {float(raw.at[i,'equity']):,.0f} | 빈칸 |")
    L.append("")

    L.append("## 6. 국가위험")
    L.append(f"- `\"-\"` → `country_risk`=0 · `crc_unclassified`=1: {int(out['crc_unclassified'].sum())}행")
    L.append("- 정제 후 분포: " + ", ".join(f"{k}: {v}" for k, v in out['country_risk'].value_counts().sort_index().items()) + "\n")

    L.append("## 7. 환율 · 시차")
    L.append(f"- `fx_chg_30d_lag30` = {t30.date()} 기준 환율 ÷ {t60.date()} 기준 환율 − 1 "
             f"(실제 사용일 {r30['date'].date()} · {r60['date'].date()}, 휴일이면 직전 영업일)")
    L.append("\n| 통화 | 기준일 환율(KRW) | USD 환산계수 | fx_chg_30d | fx_chg_30d_lag30 |\n|---|---|---|---|---|")
    for c in ["USD", "EUR", "JPY", "CNY"]:
        L.append(f"| {c} | {fx_ref.loc[FX_CODE[c][0],'krw_close']} ({FX_CODE[c][0]}) | {to_usd_factor(c):.6f} | "
                 f"{fx_ref.loc[FX_CODE[c][0],'chg_30d']:.4f} | {lag[c]:.4f} |")
    L.append("")

    L.append("## 8. 정제 후 남은 빈칸")
    na = out.isna().sum()
    na = na[na > 0]
    L.append("| 열 | 빈칸 | 사유 |\n|---|---|---|")
    reason = {"debt_to_equity": "자본잠식(5칸, 의도적으로 채우지 않음)",
              "dpd_trend": "최근/직전 3개월 평균 연체일 중 하나 이상 빈칸 — 규칙 미정, **확인 필요**"}
    for c, v in na.items():
        L.append(f"| {c} | {v} | {reason.get(c, '확인 필요')} |")
    if na.empty:
        L.append("| – | 0 | – |")
    L.append("")

    OUT_MD.write_text("\n".join(L), encoding="utf-8")
    print(f"저장: {OUT_CSV.relative_to(ROOT)} ({out.shape[0]}행 × {out.shape[1]}열)")
    print(f"저장: {OUT_MD.relative_to(ROOT)}")
    print(f"unit_flag={int(out['unit_flag'].sum())}, fin_missing={int(out['fin_missing'].sum())}, "
          f"neg_equity={int(out['neg_equity'].sum())}, crc_unclassified={int(out['crc_unclassified'].sum())}")
    print("남은 빈칸:", na.to_dict())


if __name__ == "__main__":
    main()
