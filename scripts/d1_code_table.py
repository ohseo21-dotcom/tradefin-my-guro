"""1일차: 결제조건 원천 표기 → 표준 코드 7종 매핑표 만들기.

실행: uv run python scripts/d1_code_table.py
입력: data/day1/d1_buyers_raw.xlsx (buyers 시트, payment_terms_raw 열) — 읽기만 한다.
출력: workbench/day1/outputs/d1_code_table.csv (utf-8-sig, 엑셀에서 한글이 깨지지 않음)
검증: 결과를 과정 코드표(data/data_dictionary.xlsx, payment_terms_map 시트)와 대조해 화면에 출력한다.

원칙: 표기 안의 단어만 근거로 쓴다. 단어만으로 정할 수 없으면 '검토 필요'로 두고 추측하지 않는다.
"""
import csv
import re
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
SRC = "data/day1/d1_buyers_raw.xlsx"
DICT = "data/data_dictionary.xlsx"
OUT = "workbench/day1/outputs/d1_code_table.csv"
REVIEW = "검토 필요"

DAYS = re.compile(r"\d+\s*(DAYS?|D)\b")


def classify(raw: str):
    """반환: (표준 코드, 판단 근거, 확신). 규칙은 위에서부터 먼저 맞는 것을 쓴다."""
    t = re.sub(r"\s+", " ", raw.strip().upper())

    # 1) 비율 분할: 30/70만 표준 코드가 있다
    if re.search(r"\b30\s*[/:]\s*70\b", t) or ("30%" in t and "70%" in t):
        return "TT_SPLIT_30_70", "'30/70'(또는 30%·70%) 비율 표기 → 선수 30% + 잔금 70%", "높음"
    if "%" in t and "100%" not in t:  # 100%는 분할이 아니라 전액
        return REVIEW, "'%' 비율 분할이지만 30/70이 아님 → 표준 7종 중 맞는 코드 없음", "낮음"

    # 2) 선수금
    if "IN ADVANCE" in t or "BEFORE SHIPMENT" in t:
        word = "in advance" if "IN ADVANCE" in t else "before shipment"
        full = "'100%' + " if "100%" in t else ""
        return "TT_ADV", f"{full}'{word}' → 선적 전 (전액) 송금", "높음"

    # 3) 신용장
    if re.search(r"\bL/?C\b", t) or "신용장" in raw:
        lc = "신용장" if "신용장" in raw else "L/C"
        if "SIGHT" in t or "일람불" in raw:
            sight = "일람불" if "일람불" in raw else "at sight"
            return "LC_SIGHT", f"'{lc}' + '{sight}' → 일람불 신용장", "높음"
        if "USANCE" in t:
            return "LC_USANCE", f"'{lc}' + 'usance' → 기한부 신용장", "높음"
        if DAYS.search(t):
            return "LC_USANCE", f"'{lc}' + 일수(sight 없음) → 기한부 신용장", "높음"
        return REVIEW, f"'{lc}'만 있고 sight/일수 없음", "낮음"

    # 4) 추심: D/P · D/A
    if re.search(r"\bD/?P\b", t) or "DOCUMENTS AGAINST PAYMENT" in t:
        return "DP", "'D/P'(Documents against payment) → 지급인도조건", "높음"
    if re.search(r"\bD/?A(\d|\b)", t) or "DOCUMENTS AGAINST ACCEPTANCE" in t:
        word = "Documents against acceptance" if "DOCUMENTS" in t else "D/A"
        return "DA", f"'{word}' → 인수인도조건", "높음"

    # 5) 사후송금
    if re.search(r"\bO/?A(\d|\b)", t) or "OPEN ACC" in t:
        word = "open account/acct" if "OPEN ACC" in t else "O/A"
        return "OA", f"'{word}' → 사후송금", "높음"
    if re.search(r"\bNET \d+", t):
        return "OA", "'Net + 일수' → 인보이스 후 N일 송금(codes 시트: OA에 Net N 포함)", "높음"
    if re.search(r"\bT/?T\b", t):
        if DAYS.search(t):
            tail = " + 'after B/L'" if "AFTER B/L" in t else ""
            return "OA", f"'T/T' + 일수{tail} → 선적 후 송금(codes 시트: T/T + 일수 = O/A)", "높음"
        return REVIEW, "'T/T'만 있고 시점(선수/사후)·일수 없음", "낮음"

    return REVIEW, "알려진 결제 방식 단어가 없음", "낮음"


df = pd.read_excel(SRC, sheet_name="buyers", dtype=object)
counts = df.payment_terms_raw.value_counts()
rows = []
for raw in counts.index:
    code, why, conf = classify(raw)
    rows.append({"원래 표기": raw, "표준 코드": code, "판단 근거(어느 단어로)": why, "확신(높음/낮음)": conf})

order = ["TT_ADV", "TT_SPLIT_30_70", "LC_SIGHT", "LC_USANCE", "DP", "DA", "OA", REVIEW]
out = pd.DataFrame(rows)
out["_k"] = out["표준 코드"].map(order.index)
out["_u"] = out["원래 표기"].str.strip().str.upper()
out = out.sort_values(["_k", "_u", "원래 표기"]).drop(columns=["_k", "_u"])
# 앞뒤 공백도 원문 그대로 남기려고 모든 칸을 따옴표로 감싼다
out.to_csv(OUT, index=False, encoding="utf-8-sig", quoting=csv.QUOTE_ALL)

# ---- 요약 · 검증 ----
out["행 수"] = out["원래 표기"].map(counts)
print(f"표기 {len(out)}종 / 행 {out['행 수'].sum()}개 → {OUT}")
print(out.groupby("표준 코드", sort=False).agg(표기=("원래 표기", "size"), 행=("행 수", "sum")).to_string())
print("\n검토 필요:")
print(out[out["표준 코드"] == REVIEW][["원래 표기", "행 수", "판단 근거(어느 단어로)"]].to_string(index=False))

m = pd.read_excel(DICT, sheet_name="payment_terms_map", header=None, skiprows=3, dtype=str)
m.columns = ["raw_variant", "raw_upper", "payment_method"]
ref = dict(zip(m.raw_upper, m.payment_method))
out["코드표"] = out["원래 표기"].str.strip().str.upper().map(ref)
hit = out[out["코드표"].notna()]
diff = hit[hit["코드표"] != hit["표준 코드"]]
print(f"\n과정 코드표와 대조: 코드표에 있는 표기 {len(hit)}종 중 일치 {len(hit) - len(diff)}종, 불일치 {len(diff)}종")
print(diff[["원래 표기", "표준 코드", "코드표"]].to_string(index=False) if len(diff) else "(불일치 없음)")
print("코드표에 없는 표기:", out[out["코드표"].isna()][["원래 표기", "표준 코드"]].values.tolist())
