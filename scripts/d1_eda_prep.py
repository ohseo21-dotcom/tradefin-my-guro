"""1일차 EDA: 품질 진단 결과를 반영한 분석용 표를 메모리에서 만든다.

실행: uv run python scripts/d1_eda_prep.py   (정리 요약만 화면에 출력)
노트북: from d1_eda_prep import load_analysis_table
입력(읽기만): data/day1/d1_buyers_raw.xlsx (buyers 시트)
              workbench/day1/outputs/d1_code_table.csv (결제조건 원래 표기 → 표준 코드)
출력: 없음. 원본과 작업 사본 어느 파일도 쓰지 않는다.

정리 규칙 (근거: workbench/day1/outputs/d1_quality_report.md)
  R1 중복: buyer_id 기준 첫 행만 남긴다(B047 · B094 · B114, 153 → 150행). §2.1
  R2 국가: country_code를 기준 키로 쓰고, 국가명은 코드별 최빈 표기로 다시 만든다
           (Germay → Germany, 터키 → Türkiye 등). §1 country
  R3 결제방식: payment_terms_raw 원문을 d1_code_table.csv의 '원래 표기'와 글자 그대로 맞춘다.
           못 맞추면 공백 정리 + 대문자로 한 번 더 맞춘다. 그래도 없으면 '미분류'(오류로 멈춤).
  R4 연체일: 정수는 그대로, '90일' · '381 days'처럼 숫자 + 단위는 숫자만 뽑는다.
           '-' · '확인중'은 0으로 두지 않고 결측(NaN) + dpd_status='확인필요'로 둔다. §2.2
  R5 연체 바이어: is_overdue = max_dpd_days > 0. 연체일이 결측이면 is_overdue도 결측이며
           연체 비율의 분모 · 분자 모두에서 뺀다.
"""
import re
import sys

import pandas as pd

SRC = "data/day1/d1_buyers_raw.xlsx"
CODE_TABLE = "workbench/day1/outputs/d1_code_table.csv"
UNIT_DAYS = re.compile(r"^\s*(\d+)\s*(일|days?)\s*$", re.IGNORECASE)


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", str(s).strip()).upper()


def parse_dpd(v):
    """연체일 셀 하나 → (일수 또는 NaN, 상태)."""
    if isinstance(v, (int, float)) and not pd.isna(v):
        return float(v), "숫자"
    m = UNIT_DAYS.match(str(v))
    if m:
        return float(m.group(1)), "단위 제거"
    return float("nan"), "확인필요"


def load_analysis_table() -> tuple[pd.DataFrame, dict]:
    """분석용 표와 정리 로그(dict)를 돌려준다."""
    raw = pd.read_excel(SRC, sheet_name="buyers", dtype=object)
    codes = pd.read_csv(CODE_TABLE, encoding="utf-8-sig", dtype=str, keep_default_na=False)
    log = {"원본 행": len(raw)}

    # R1 중복
    df = raw.drop_duplicates(subset="buyer_id", keep="first").copy()
    log["중복 제거 후 행"] = len(df)
    log["중복 buyer_id"] = sorted(raw.loc[raw["buyer_id"].duplicated(), "buyer_id"])

    # R2 국가명
    std_name = raw.groupby("country_code")["country"].agg(lambda s: s.value_counts().index[0])
    df["country_std"] = df["country_code"].map(std_name)
    log["국가명 바뀐 행"] = int((df["country"] != df["country_std"]).sum())

    # R3 결제방식
    exact = dict(zip(codes["원래 표기"], codes["표준 코드"]))
    normed = {_norm(k): v for k, v in exact.items()}
    df["payment_code"] = df["payment_terms_raw"].map(exact)
    miss = df["payment_code"].isna()
    df.loc[miss, "payment_code"] = df.loc[miss, "payment_terms_raw"].map(lambda s: normed.get(_norm(s)))
    log["결제조건 정규화로 맞춘 행"] = int(miss.sum() - df["payment_code"].isna().sum())
    unmapped = df.loc[df["payment_code"].isna(), "payment_terms_raw"].tolist()
    if unmapped:
        raise ValueError(f"코드표에 없는 결제조건 표기: {unmapped}")

    # R4 연체일
    parsed = df["max_dpd_days"].map(parse_dpd)
    df["max_dpd_days_raw"] = df["max_dpd_days"]
    df["max_dpd_days"] = parsed.map(lambda t: t[0]).astype(float)
    df["dpd_status"] = parsed.map(lambda t: t[1])
    log["연체일 상태"] = df["dpd_status"].value_counts().to_dict()
    log["연체일 확인필요"] = df.loc[df["dpd_status"] == "확인필요", ["buyer_id", "max_dpd_days_raw"]].values.tolist()

    # R5 연체 바이어
    df["is_overdue"] = (df["max_dpd_days"] > 0).astype("boolean")
    df.loc[df["max_dpd_days"].isna(), "is_overdue"] = pd.NA

    cols = ["buyer_id", "country_code", "country_std", "region", "payment_terms_raw",
            "payment_code", "max_dpd_days_raw", "max_dpd_days", "dpd_status", "is_overdue"]
    return df[cols].reset_index(drop=True), log


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    table, log = load_analysis_table()
    for k, v in log.items():
        print(f"{k}: {v}")
    print(table.head())
