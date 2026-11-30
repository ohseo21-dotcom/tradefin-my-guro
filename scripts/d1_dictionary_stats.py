"""1일차: 데이터 사전(d1_data_dictionary.md)에 넣을 열별 실측 통계 — 읽기 · 집계만 한다.

실행: uv run python scripts/d1_dictionary_stats.py
- 결측 수: 빈 셀 수(153행 기준, 중복 3행 포함)
- 관측 범위: 숫자 셀(int/float)만 대상. 글자 셀은 개수만 센다.
"""
import sys

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
df = pd.read_excel("data/day1/d1_buyers_raw.xlsx", sheet_name="buyers", dtype=object)


def is_num(v):
    return isinstance(v, (int, float)) and not pd.isna(v)


print(f"행 {len(df)} · 열 {df.shape[1]}")
for c in df.columns:
    s = df[c]
    miss = int(s.isna().sum())
    nums = pd.to_numeric(s[s.map(is_num)])
    text = int(s.map(lambda v: isinstance(v, str)).sum())
    line = f"{c} | 결측 {miss} | 고유 {s.nunique()} | 글자셀 {text}"
    if len(nums) and c != "buyer_id":
        line += (f" | 숫자셀 {len(nums)} 최소 {nums.min()} 중앙 {nums.median()} 최대 {nums.max()}"
                 f" | 0인 셀 {(nums == 0).sum()} | 음수 {(nums < 0).sum()}")
    elif s.nunique() <= 10:
        line += f" | 값 {sorted(s.dropna().astype(str).unique())}"
    print(line)
