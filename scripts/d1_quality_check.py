"""1일차: 바이어 원본(d1_buyers_raw.xlsx) 품질 진단 — 읽기 · 집계만 한다(정제 없음).

실행: uv run python scripts/d1_quality_check.py
결과는 화면 출력만 한다. 보고서(workbench/day1/outputs/d1_quality_report.md)의 숫자 근거.
엑셀 행 번호(xl_row) = DataFrame 인덱스 + 2 (1행이 머리글).
"""
import collections
import re
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
SRC = "data/day1/d1_buyers_raw.xlsx"

df = pd.read_excel(SRC, sheet_name="buyers", dtype=object)  # 셀 원래 유형 유지
df.insert(0, "xl_row", df.index + 2)
cols = [c for c in df.columns if c != "xl_row"]


def is_blank(v):
    return v is None or (isinstance(v, float) and pd.isna(v))


def section(t):
    print(f"\n===== {t} =====")


# 1) 열별 개요: 셀 유형 분포 · 결측 · 고유값
section("열별 개요")
for c in cols:
    s = df[c]
    types = collections.Counter(type(v).__name__ for v in s if not is_blank(v))
    ws = sum(1 for v in s if isinstance(v, str) and v != v.strip())
    print(f"{c} | 결측 {s.map(is_blank).sum()} | 유형 {dict(types)} | 고유 {s.nunique()} | 앞뒤공백 {ws}")

# 2) 중복
section("중복")
full = df[df.duplicated(subset=cols, keep=False)]
print("완전 중복 행(전 열 동일):", full[["xl_row", "buyer_id"]].values.tolist())
dup_id = df[df.buyer_id.duplicated(keep=False)].sort_values(["buyer_id", "xl_row"])
for bid, g in dup_id.groupby("buyer_id"):
    diff = [c for c in cols if g[c].astype(str).nunique() > 1]
    print(bid, "행", g.xl_row.tolist(), "다른 열:", diff, g[diff].values.tolist() if diff else "")
print("고유 buyer_id 수:", df.buyer_id.nunique(), "/ 행 수:", len(df))
norm = df.buyer_name.str.lower().str.replace(r"[^a-z0-9]", "", regex=True)
print("이름 정규화 후 중복:", df[norm.duplicated(keep=False)][["xl_row", "buyer_id", "buyer_name"]].values.tolist())

# 3) 숫자 열에 들어간 글자
section("숫자처럼 보이는 글자(숫자 정의 열의 str 셀)")
num_cols = ["ar_balance", "max_dpd_days", "overdue_amount", "pay_score", "oecd_crc",
            "revenue_usd_fy2025", "current_ratio_fy2025", "debt_to_equity_fy2025",
            "dso_fy2025", "op_margin_fy2025"]
for c in num_cols:
    for _, r in df[df[c].map(lambda v: isinstance(v, str))].iterrows():
        print(c, r.xl_row, r.buyer_id, repr(r[c]), r.ar_currency)
    floats = df[df[c].map(lambda v: isinstance(v, float) and not pd.isna(v) and c in
                          ("ar_balance", "overdue_amount", "max_dpd_days"))]
    for _, r in floats.iterrows():
        print(c, "(소수)", r.xl_row, r.buyer_id, r[c], r.ar_currency)

# 4) 날짜 형식
section("since_date 형식")
pats = [
    ("YYYY-MM-DD", r"^\d{4}-\d{2}-\d{2}$"),
    ("YYYY.M.D", r"^\d{4}\.\d{1,2}\.\d{1,2}$"),
    ("DD/MM/YYYY 또는 MM/DD/YYYY", r"^\d{2}/\d{2}/\d{4}$"),
    ("Mon D YYYY", r"^[A-Z][a-z]{2} \d{1,2} \d{4}$"),
]
fmt = {}
for _, r in df.iterrows():
    v = r.since_date
    f = next((n for n, p in pats if isinstance(v, str) and re.match(p, v.strip())), "기타")
    fmt.setdefault(f, []).append((r.xl_row, v))
for f, vals in fmt.items():
    print(f, len(vals), [v for _, v in vals[:4]])
slash = [v for _, v in fmt.get("DD/MM/YYYY 또는 MM/DD/YYYY", [])]
a, b = zip(*[(int(v[:2]), int(v[3:5])) for v in slash])
print("슬래시형: 앞자리>12", sum(x > 12 for x in a), "| 뒷자리>12", sum(x > 12 for x in b),
      "| 둘 다 ≤12(모호)", sum(x <= 12 and y <= 12 for x, y in zip(a, b)))
print("모호 예:", [v for v in slash if int(v[:2]) <= 12 and int(v[3:5]) <= 12][:5])
# 기준일(2026-09-30) 이후 날짜
for f, vals in fmt.items():
    for row, v in vals:
        d = pd.to_datetime(v, dayfirst=(f.startswith("DD")), errors="coerce")
        if pd.notna(d) and d > pd.Timestamp("2026-09-30"):
            print("기준일 이후:", row, v)

# 5) 정합성 점검
section("정합성")
print("country × country_code:")
print(df.groupby(["country_code", "country"]).size().to_string())
print("\nar_currency 값:", df.ar_currency.map(repr).value_counts().to_dict())
print("통화 × 국가코드:", df.groupby(["ar_currency", "country_code"]).size().to_dict())
print("\nsegment × buyer_type × industry:")
print(df.groupby(["segment", "buyer_type", df.industry.fillna("<결측>")]).size().to_string())
print("industry 결측 행:", df[df.industry.map(is_blank)][["xl_row", "buyer_id", "buyer_name", "segment"]].values.tolist())
print("\noecd_crc '-' 국가:", sorted(df[df.oecd_crc.astype(str) == "-"].country_code.unique()))
print("oecd_crc 숫자 국가:", df[df.oecd_crc.astype(str) != "-"].groupby("country_code").oecd_crc.unique().to_dict())


def to_num(v):  # 진단용 임시 해석(정제 아님)
    return v if isinstance(v, (int, float)) and not is_blank(v) else None


ar, od, dpd = df.ar_balance.map(to_num), df.overdue_amount.map(to_num), df.max_dpd_days.map(to_num)
print("\n연체일>0 인데 미납=0:", df[(dpd > 0) & (od == 0)][["xl_row", "buyer_id"]].values.tolist())
print("연체일=0 인데 미납>0:", df[(dpd == 0) & (od > 0)][["xl_row", "buyer_id"]].values.tolist())
print("미납 > 잔액:", df[(od > ar)][["xl_row", "buyer_id", "ar_balance", "overdue_amount"]].values.tolist())
print("잔액 결측 행:", df[df.ar_balance.map(is_blank)][["xl_row", "buyer_id", "max_dpd_days", "overdue_amount"]].values.tolist())
print("잔액 상위 5:", df.assign(a=ar).nlargest(5, "a")[["xl_row", "buyer_id", "ar_balance", "ar_currency"]].values.tolist())
print("pay_score 범위:", df.pay_score.map(to_num).min(), "~", df.pay_score.map(to_num).max(),
      "| 50 미만:", df[df.pay_score.map(to_num) < 50][["xl_row", "buyer_id", "pay_score"]].values.tolist())

section("재무 열 결측 패턴 · 요약문 대조")
fin = ["revenue_usd_fy2025", "current_ratio_fy2025", "debt_to_equity_fy2025", "dso_fy2025", "op_margin_fy2025"]
not_recv = df.fin_summary_text.str.contains("not received", na=False)
print("'not received' 행:", not_recv.sum(), "| 그중 재무 5열 모두 빈칸:", df[not_recv][fin].isna().all(axis=1).sum())
nd = df.fin_summary_text.str.contains("not disclosed", na=False)
print("'not disclosed' 행:", nd.sum(), "| 그중 1개 이상 빈칸:", df[nd][fin].isna().any(axis=1).sum())
other = ~not_recv & ~nd
print("요약문에 미공개 언급 없는데 빈칸 있는 행:",
      df[other & df[fin].isna().any(axis=1)][["xl_row", "buyer_id"] + fin].values.tolist())
mism = []
for _, r in df.iterrows():
    t = r.fin_summary_text
    m = re.search(r"USD ([\d.]+)M", t)
    if m and to_num(r.revenue_usd_fy2025) is not None and abs(float(m.group(1)) * 1e6 - r.revenue_usd_fy2025) > 0.06e6:
        mism.append(("매출", r.xl_row, r.buyer_id, m.group(0), r.revenue_usd_fy2025))
    m = re.search(r"(?:operating margin |operating loss \()(-?[\d.]+)%", t)
    if m and to_num(r.op_margin_fy2025) is not None and abs(float(m.group(1)) / 100 - r.op_margin_fy2025) > 0.0006:
        mism.append(("영업이익률", r.xl_row, r.buyer_id, m.group(0), r.op_margin_fy2025))
print("요약문 vs 숫자 불일치:", mism)
print("부채비율 음수:", df[df.debt_to_equity_fy2025.map(to_num) < 0][["xl_row", "buyer_id", "debt_to_equity_fy2025"]].values.tolist())
print("영업이익률 |값|>1 (퍼센트 단위 의심):", df[df.op_margin_fy2025.map(to_num).abs() > 1][["xl_row", "buyer_id"]].values.tolist())
print("유동비율 ≤0 또는 >10:", df[(df.current_ratio_fy2025.map(to_num) <= 0) | (df.current_ratio_fy2025.map(to_num) > 10)][["xl_row", "buyer_id", "current_ratio_fy2025"]].values.tolist())
print("DSO ≤0 또는 >365:", df[(df.dso_fy2025.map(to_num) <= 0) | (df.dso_fy2025.map(to_num) > 365)][["xl_row", "buyer_id", "dso_fy2025"]].values.tolist())
print("DSO 정수 셀:", df[df.dso_fy2025.map(lambda v: isinstance(v, int))][["xl_row", "buyer_id", "dso_fy2025"]].values.tolist())

section("결제조건 표기 → 코드표(payment_terms_map) 대조")
m = pd.read_excel("data/data_dictionary.xlsx", sheet_name="payment_terms_map",
                  header=None, skiprows=3, dtype=str)
m.columns = ["raw_variant", "raw_upper", "payment_method"]
up = df.payment_terms_raw.str.strip().str.upper()
print("원천 표기 종류:", df.payment_terms_raw.nunique(), "| TRIM·UPPER 후:", up.nunique())
print("대소문자만 다른 표기 묶음 수:", (df.payment_terms_raw.str.strip().groupby(up).nunique() > 1).sum())
miss = df[~up.isin(set(m.raw_upper))]
print("TRIM·UPPER 후 코드표 미매칭 행:", len(miss), miss.payment_terms_raw.map(repr).value_counts().to_dict())
print("코드 분포(매칭분):", up.map(dict(zip(m.raw_upper, m.payment_method))).value_counts(dropna=False).to_dict())
