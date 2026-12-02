"""3일차 실습 C: 한빛식당(가상) 점심 기록 품질 진단 — 읽기 · 집계만 한다(정제 없음).

실행: uv run python scripts/lunch_quality.py
입력: labs/day3/lab-c/hanbit_lunch_log.csv (UTF-8 BOM, 읽기만)
출력: workbench/day3/outputs/lunch_quality.md + 화면 요약
csv_row = DataFrame 인덱스 + 2 (1행이 머리글).
날짜 해석(_date)은 계산용 임시 열이며 원본은 바꾸지 않는다.
"""
import collections
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
SRC = Path("labs/day3/lab-c/hanbit_lunch_log.csv")
OUT = Path("workbench/day3/outputs/lunch_quality.md")

df = pd.read_csv(SRC, encoding="utf-8-sig", dtype=str, keep_default_na=False)
COLS = list(df.columns)
df.insert(0, "csv_row", df.index + 2)

# ---------- 계산용 날짜 해석 ----------
PATTERNS = [
    ("YYYY-MM-DD", re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")),
    ("YYYY/MM/DD", re.compile(r"^(\d{4})/(\d{1,2})/(\d{1,2})$")),
    ("YYYY.M.D", re.compile(r"^(\d{4})\.(\d{1,2})\.(\d{1,2})$")),
    ("M월 D일", re.compile(r"^(\d{1,2})월\s*(\d{1,2})일$")),
]


def parse_date(s):
    s = s.strip()
    for name, pat in PATTERNS:
        m = pat.match(s)
        if m:
            g = [int(x) for x in m.groups()]
            if name == "M월 D일":
                mo, d = g
                y = 2025 if mo >= 10 else 2026
            else:
                y, mo, d = g
            return name, date(y, mo, d)
    return "알 수 없음", None


parsed = df["날짜"].map(parse_date)
df["_fmt"] = parsed.map(lambda t: t[0])
df["_date"] = parsed.map(lambda t: t[1])

KO_DAYS = "월화수목금토일"
EN_DAYS = {"Mon": 0, "Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4, "Sat": 5, "Sun": 6}


def written_wd(s):
    s = s.strip()
    if s in EN_DAYS:
        return EN_DAYS[s]
    if s and s[0] in KO_DAYS:
        return KO_DAYS.index(s[0])
    return None


df["_wd_written"] = df["요일"].map(written_wd)
df["_wd_actual"] = df["_date"].map(lambda d: d.weekday() if d else None)

holiday = df["비고"].str.strip() == "휴무"
work = df[~holiday]


def ex(sub, col, n=2):
    """예시 n개 — 원본 글자 그대로(행 번호 함께)."""
    out = []
    for _, r in sub.head(n).iterrows():
        v = r[col] if isinstance(col, str) else " / ".join(f"{c}={r[c]}" for c in col)
        out.append(f"`{v}` (행 {r['csv_row']})")
    return " · ".join(out) if out else "-"


def num(s):
    return float(s) if s.strip() != "" else None


rows = []  # (종류, 줄 수, 예시, 메모)

# 1 날짜 형식 섞임
bad_fmt = df[df["_fmt"] != "YYYY-MM-DD"]
fmt_cnt = collections.Counter(bad_fmt["_fmt"])
rows.append(("날짜 형식 섞임", len(bad_fmt), ex(bad_fmt, "날짜"),
             " · ".join(f"{k} {v}" for k, v in fmt_cnt.items())))

# 2 요일 표기 섞임
STD_WD = set("월화수목금")
bad_wd = df[~df["요일"].isin(STD_WD)]
wd_kind = collections.Counter(
    "영문" if v in EN_DAYS else ("'요일' 붙음" if v.endswith("요일") else "기타") for v in bad_wd["요일"])
rows.append(("요일 표기 섞임", len(bad_wd), ex(bad_wd, "요일"),
             " · ".join(f"{k} {v}" for k, v in wd_kind.items())))
wd_mismatch = df[df["_wd_written"].notna() & (df["_wd_written"] != df["_wd_actual"])]
rows.append(("(덧붙임) 적힌 요일 ≠ 실제 요일", len(wd_mismatch), ex(wd_mismatch, ["날짜", "요일"]),
             "실제 요일은 날짜에서 계산"))

# 3 같은 날짜가 두 줄
dup = df[df["_date"].notna() & df.duplicated("_date", keep=False)]
n_exact = n_recount = n_other = 0
for _, g in dup.groupby("_date"):
    if g["비고"].str.contains("재집계").any():
        n_recount += 1
    elif len(g.drop_duplicates(subset=COLS)) == 1:
        n_exact += 1
    else:
        n_other += 1
rows.append(("같은 날짜가 두 줄", len(dup), ex(dup, ["날짜", "식수", "비고"]),
             f"날짜 {dup['_date'].nunique()}개 — 완전 중복 {n_exact} · 재집계 쌍 {n_recount} · 기타 {n_other}"))

# 4 휴무 줄
hol = df[holiday]
rows.append(("휴무 줄", len(hol), ex(hol, ["날짜", "출근예정", "식수"]), "출근예정 · 식수 0"))

# 5 식수 빈칸
meal_blank = df[df["식수"].str.strip() == ""]
rows.append(("식수 빈칸", len(meal_blank), ex(meal_blank, ["날짜", "비고"]), ""))

# 6 불가능해 보이는 식수
def impossible(r):
    a, s = num(r["출근예정"]), num(r["식수"])
    if a is None or s is None:
        return None
    if s > a:
        return "식수 > 출근예정"
    if s < 0.2 * a:
        return "식수 < 출근예정의 20%"
    return None


work_reason = work.apply(impossible, axis=1)
imp = work[work_reason.notna()].copy()
imp["_why"] = work_reason[work_reason.notna()]
rows.append(("불가능해 보이는 식수", len(imp), ex(imp, ["날짜", "출근예정", "식수"]),
             " · ".join(f"{k} {v}" for k, v in collections.Counter(imp["_why"]).items())))

# 7 날씨 표기 섞임 (휴무 제외)
STD_W = {"맑음", "흐림", "비", "눈"}
bad_w = work[~work["날씨"].isin(STD_W)]
w_cnt = collections.Counter(v if v else "(빈칸)" for v in bad_w["날씨"])
rows.append(("날씨 표기 섞임", len(bad_w), ex(bad_w, "날씨"),
             " · ".join(f"{k} {v}" for k, v in w_cnt.most_common())))

# 8 최고기온 단위 · 빈칸
unit = df[df["최고기온"].str.contains("℃|°C", regex=True)]
u_cnt = collections.Counter("°C" if "°C" in v else "℃" for v in unit["최고기온"])
rows.append(("최고기온 단위(℃ · °C)", len(unit), ex(unit, "최고기온"),
             " · ".join(f"{k} {v}" for k, v in u_cnt.items())))
t_blank = work[work["최고기온"].str.strip() == ""]
rows.append(("최고기온 빈칸(휴무 제외)", len(t_blank), ex(t_blank, ["날짜", "최고기온"]), ""))

# 9 메뉴 · 행사 이름 섞임
MENU_VAR = ["돈까스", "카레라이스", "제육", "치킨마요덮밥", "김치 찌개"]
EVENT_VAR = ["외부손님", "전사교육"]
mv = df[df["메인메뉴"].isin(MENU_VAR)]
evv = df[df["행사"].isin(EVENT_VAR)]
rows.append(("메뉴 이름 섞임", len(mv), ex(mv, "메인메뉴"),
             " · ".join(f"{k} {v}" for k, v in collections.Counter(mv["메인메뉴"]).items())))
rows.append(("행사 이름 섞임", len(evv), ex(evv, "행사"),
             " · ".join(f"{k} {v}" for k, v in collections.Counter(evv["행사"]).items())))

# 10 출근예정 빈칸
att_blank = df[df["출근예정"].str.strip() == ""]
rows.append(("출근예정 빈칸", len(att_blank), ex(att_blank, ["날짜", "요일", "식수"]), ""))

# ---------- 비고 ----------
note_cnt = collections.Counter(v for v in df["비고"] if v.strip())

# ---------- 사람이 정할 줄 ----------
decide = []
for _, r in imp.iterrows():
    decide.append((r["csv_row"], r["날짜"], r["출근예정"], r["식수"], r["비고"] or "(빈칸)", r["_why"]))
for _, r in wd_mismatch.iterrows():
    decide.append((r["csv_row"], r["날짜"], r["출근예정"], r["식수"], r["비고"] or "(빈칸)",
                   f"적힌 요일 '{r['요일']}' ≠ 실제 '{KO_DAYS[int(r['_wd_actual'])]}'"))
decide.sort()

# ---------- md 쓰기 ----------
dates = df["_date"].dropna()
L = []
L.append("# 한빛식당(가상) 점심 기록 품질 진단\n")
L.append(f"- 원본: `{SRC.as_posix()}` (읽기만 함, UTF-8 BOM)")
L.append("- 만든 코드: `scripts/lunch_quality.py` — 숫자는 모두 이 코드의 출력값")
L.append("- 행 번호는 CSV 줄 번호(1행 = 머리글). 예시는 원본 글자 그대로\n")
L.append("## 1. 줄 수 · 열 이름 · 날짜 범위\n")
L.append("| 항목 | 값 |\n|---|---|")
L.append(f"| 데이터 줄 수(머리글 제외) | {len(df)} |")
L.append(f"| 열 수 | {len(COLS)} |")
L.append(f"| 열 이름 | {' · '.join(COLS)} |")
L.append(f"| 날짜 범위(해석 후) | {min(dates)} ~ {max(dates)} |")
L.append(f"| 해석 못 한 날짜 | {int(df['_date'].isna().sum())} |")
L.append(f"| 휴무 제외 줄 수 | {len(work)} |\n")
L.append("## 2. 엉망인 곳 — 종류별\n")
L.append("| 종류 | 줄 수 | 예시 2개(원본 그대로) | 내역 |\n|---|---:|---|---|")
for k, n, e, m in rows:
    L.append(f"| {k} | {n} | {e} | {m} |")
L.append("\n- '불가능해 보이는 식수'의 '너무 적음' 선은 출근예정의 20%(정제 규칙 R6와 같은 선)로 셌다. 휴무 줄은 제외.")
L.append("- 날씨 · 최고기온 빈칸은 휴무 줄을 빼고 셌다(휴무 줄은 모두 빈칸).\n")
L.append("## 3. 비고 열의 글과 줄 수\n")
L.append("| 비고 | 줄 수 |\n|---|---:|")
for k, v in note_cnt.most_common():
    L.append(f"| {k} | {v} |")
L.append(f"| (빈칸) | {int((df['비고'].str.strip() == '').sum())} |\n")
L.append("## 4. 사람이 정해야 할 줄\n")
L.append("지울지 고칠지 사람이 정한다(이 보고서는 판단하지 않음).\n")
L.append("| 행 | 날짜(원본) | 출근예정 | 식수 | 비고 | 걸린 까닭 |\n|---:|---|---:|---:|---|---|")
for d in decide:
    L.append("| " + " | ".join(str(x) if x != "" else "(빈칸)" for x in d) + " |")
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text("\n".join(L) + "\n", encoding="utf-8")

# ---------- 화면 요약 ----------
print(f"줄 수 {len(df)} · 열 {len(COLS)} · 날짜 {min(dates)} ~ {max(dates)}")
for k, n, e, m in rows:
    print(f"{k}: {n}  [{m}]")
print("비고:", dict(note_cnt))
print("사람이 정할 줄:")
for d in decide:
    print("  ", d)
print("작성:", OUT.as_posix())
