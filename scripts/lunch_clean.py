"""3일차 실습 C: 한빛식당(가상) 점심 기록 정제 — workbench/day3/outputs/lunch_rules.md 표 그대로.

실행: uv run python scripts/lunch_clean.py
입력: labs/day3/lab-c/hanbit_lunch_log.csv (UTF-8 BOM, 읽기만)
출력: workbench/day3/outputs/lunch_clean.csv (UTF-8 BOM, 10열, 날짜순)
      workbench/day3/outputs/lunch_clean_log.md (규칙별 고친 · 뺀 줄 수)
적용 순서: R1 → R2 → R3 → R4 → R5 → R10 → R6 → R7 → R8 → R9
'수기 집계' 줄: 수강생 결정 = 뺀다.
"""
import math
import re
import sys
from datetime import date
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
SRC = Path("labs/day3/lab-c/hanbit_lunch_log.csv")
OUT_CSV = Path("workbench/day3/outputs/lunch_clean.csv")
OUT_LOG = Path("workbench/day3/outputs/lunch_clean_log.md")
HANDWRITTEN_DECISION = "뺀다"  # 수강생 결정('수기 집계' 줄)

df = pd.read_csv(SRC, encoding="utf-8-sig", dtype=str, keep_default_na=False)
COLS = list(df.columns)
n_start = len(df)
log = []  # (적용 순서, 번호, 규칙, 고친/뺀 줄 수, 남은 줄 수)


def record(order, rid, desc, n):
    log.append((order, rid, desc, n, len(df)))
    print(f"{rid}: {n} (남은 줄 {len(df)})")


# ---------- R1 날짜 ----------
def parse_date(s):
    s = s.strip()
    m = re.match(r"^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$", s)
    if m:
        y, mo, d = map(int, m.groups())
        return date(y, mo, d)
    m = re.match(r"^(\d{1,2})월\s*(\d{1,2})일$", s)
    if m:
        mo, d = map(int, m.groups())
        return date(2025 if mo >= 10 else 2026, mo, d)
    raise ValueError(f"해석 못 한 날짜: {s!r}")


new_dates = df["날짜"].map(lambda s: parse_date(s).isoformat())
n = int((new_dates != df["날짜"]).sum())
df["날짜"] = new_dates
record(1, "R1", "날짜를 YYYY-MM-DD로", n)

# ---------- R2 요일 다시 계산 ----------
KO = "월화수목금토일"
EN = {"Mon": 0, "Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4, "Sat": 5, "Sun": 6}


def written_wd(s):
    s = s.strip()
    if s in EN:
        return EN[s]
    return KO.index(s[0]) if s and s[0] in KO else None


actual = df["날짜"].map(lambda s: date.fromisoformat(s).weekday())
written = df["요일"].map(written_wd)
n = int((written != actual).sum())  # 실제와 달랐던 줄만
df["요일"] = actual.map(lambda i: KO[i])
record(2, "R2", "요일을 날짜에서 다시 계산(실제와 달랐던 줄만 셈)", n)

# ---------- R3 휴무 ----------
mask = df["비고"].str.strip() == "휴무"
n = int(mask.sum())
df = df[~mask].reset_index(drop=True)
record(3, "R3", "휴무 줄 빼기", n)

# ---------- R4 같은 날짜 두 줄 ----------
keep_idx = []
for _, g in df.groupby("날짜", sort=False):
    rec = g[g["비고"].str.contains("재집계")]
    keep_idx.append(rec.index[-1] if len(rec) else g.index[-1])
n = len(df) - len(keep_idx)
df = df.loc[sorted(keep_idx)].reset_index(drop=True)
record(4, "R4", "같은 날짜 두 줄 → 재집계 줄(없으면 나중 줄)만 남김", n)

# ---------- R5 식수 빈칸 ----------
mask = df["식수"].str.strip() == ""
n = int(mask.sum())
df = df[~mask].reset_index(drop=True)
record(5, "R5", "식수 빈칸 줄 빼기", n)

# ---------- R10 출근예정 빈칸 채우기 ----------
df = df.sort_values("날짜", kind="stable").reset_index(drop=True)
filled = []
n = 0
for i in df.index[df["출근예정"].str.strip() == ""]:
    wd = df.at[i, "요일"]
    prev = df.loc[:i - 1]
    prev = prev[(prev["요일"] == wd) & (prev["출근예정"].str.strip() != "")]
    vals = prev["출근예정"].astype(int).tail(4).tolist()
    med = pd.Series(vals).median()
    v = int(math.floor(med + 0.5))  # 반올림(0.5는 올림)
    filled.append((df.at[i, "날짜"], wd, vals, med, v))
    df.at[i, "출근예정"] = str(v)
    n += 1
record(6, "R10", "출근예정 빈칸 → 같은 요일 바로 앞 4개의 가운데 값(반올림)", n)
for f in filled:
    print("   R10 채움:", f)

# ---------- R6 불가능한 식수 ----------
a = df["출근예정"].astype(int)
s = df["식수"].astype(int)
bad = (s > a) | (s < 0.2 * a)
hand = df["비고"].str.strip() == "수기 집계"
if HANDWRITTEN_DECISION == "뺀다":
    drop = bad | hand
else:  # "×10 보정"
    df.loc[hand, "식수"] = (s[hand] * 10).astype(str)
    drop = bad & ~hand
removed = df[drop][["날짜", "출근예정", "식수", "비고"]].values.tolist()
n = int(drop.sum())
df = df[~drop].reset_index(drop=True)
record(7, "R6", f"불가능한 식수 줄 빼기('수기 집계' 줄: {HANDWRITTEN_DECISION})", n)
for r in removed:
    print("   R6 뺌:", r)

# ---------- R7 날씨 ----------
WMAP = {"맑": "맑음", "sunny": "맑음", "구름많음": "흐림", "cloudy": "흐림",
        "rain": "비", "우천": "비", "소나기": "비", "흐리고 비": "비", "snow": "눈", "": "모름"}
new = df["날씨"].map(lambda v: WMAP.get(v.strip(), v.strip()))
n = int((new != df["날씨"]).sum())
df["날씨"] = new
assert set(df["날씨"]) <= {"맑음", "흐림", "비", "눈", "모름"}, set(df["날씨"])
record(8, "R7", "날씨를 맑음 · 흐림 · 비 · 눈(빈칸 → 모름)으로", n)

# ---------- R8 최고기온 ----------
new = df["최고기온"].map(lambda v: re.sub(r"℃|°C|\s", "", v))
n = int((new != df["최고기온"]).sum())
df["최고기온"] = new
for v in df["최고기온"]:
    if v != "":
        float(v)  # 숫자인지 확인
record(9, "R8", "최고기온 단위 · 공백 떼기", n)

# ---------- R9 이름 통일 ----------
MENU = {"돈까스": "돈가스", "카레라이스": "카레", "제육": "제육볶음",
        "치킨마요덮밥": "치킨마요", "김치 찌개": "김치찌개"}
EVENT = {"외부손님": "외부 손님 방문", "전사교육": "전사 교육"}
nm = int(df["메인메뉴"].isin(MENU).sum())
ne = int(df["행사"].isin(EVENT).sum())
df["메인메뉴"] = df["메인메뉴"].replace(MENU)
df["행사"] = df["행사"].replace(EVENT)
n = nm + ne
record(10, "R9", f"메뉴 · 행사 이름 통일(메뉴 {nm} + 행사 {ne})", n)

# ---------- 마지막 정리 ----------
df["월급날"] = (df["월급날"].str.strip() == "Y").astype(int)
df["출근예정"] = df["출근예정"].astype(int)
df["식수"] = df["식수"].astype(int)
df = df.sort_values("날짜").reset_index(drop=True)[COLS]
assert df["날짜"].is_unique
OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

L = ["# 한빛식당(가상) 점심 기록 정제 로그\n",
     "- 규칙: `workbench/day3/outputs/lunch_rules.md` · 코드: `scripts/lunch_clean.py`",
     "- 세는 법: 그 규칙을 적용할 때 남아 있는 줄에서 셈. R2는 실제 요일과 달랐던 줄만. R9는 메뉴 + 행사\n",
     f"처음 줄 수 **{n_start}** → 남은 줄 수 **{len(df)}** (날짜 {df['날짜'].min()} ~ {df['날짜'].max()})\n",
     "| 적용 순서 | 번호 | 규칙 | 고친(뺀) 줄 수 | 적용 뒤 남은 줄 |",
     "|---:|---|---|---:|---:|"]
for o, rid, desc, cnt, left in log:
    L.append(f"| {o} | {rid} | {desc} | {cnt} | {left} |")
L.append("\n## R10으로 채운 출근예정\n")
L.append("| 날짜 | 요일 | 바로 앞 같은 요일 4개 | 가운데 값 | 채운 값 |\n|---|---|---|---:|---:|")
for d, wd, vals, med, v in filled:
    L.append(f"| {d} | {wd} | {' · '.join(map(str, vals))} | {med} | {v} |")
L.append(f"\n## R6로 뺀 줄('수기 집계' 줄: {HANDWRITTEN_DECISION})\n")
L.append("| 날짜 | 출근예정 | 식수 | 비고 |\n|---|---:|---:|---|")
for d, a_, s_, note in removed:
    L.append(f"| {d} | {a_} | {s_} | {note or '(빈칸)'} |")
OUT_LOG.write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"처음 {n_start} → 남은 {len(df)}")
print("작성:", OUT_CSV.as_posix(), OUT_LOG.as_posix())
