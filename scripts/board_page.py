"""바이어 리스크 한눈에 — 보드 첫 화면(v1)을 HTML 한 장으로 만든다.

입력: labs/day3/lab-d/buyer_board.csv (읽기만)
출력: workbench/day3/outputs/buyer_board.html
실행: uv run python scripts/board_page.py

- 숫자는 모두 이 스크립트가 CSV에서 계산한다. HTML은 손으로 고치지 않는다.
- 모양은 workbench/day3/outputs/design.md 의 토큰(TOKENS)만 쓴다.
- 같은 입력이면 같은 결과(실행 시각 등은 넣지 않는다).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

from contrast_check import contrast  # scripts/contrast_check.py

# ── design.md 2절 토큰(값을 바꾸면 design.md 도 같이 바꾼다) ─────────────────
TOKENS = {
    # 색 6개
    "bg": "#F6F6F4",
    "surface": "#FFFFFF",
    "border": "#DEDED9",
    "text": "#1B1D21",
    "text-muted": "#5C6069",
    "accent": "#1F5C99",
    "on-accent": "#FFFFFF",
    # 등급 색 4개 + 라벨 글자색
    "grade-s": "#2E7D4F",
    "grade-a": "#B7C94A",
    "grade-b": "#F2B33D",
    "grade-c": "#C0392B",
    "on-grade-s": "#FFFFFF",
    "on-grade-a": "#1B1D21",
    "on-grade-b": "#1B1D21",
    "on-grade-c": "#FFFFFF",
    # 글꼴
    "font": "'Noto Sans KR', sans-serif",
    # 글자 크기 6단계
    "fs-xs": "12px",
    "fs-sm": "14px",
    "fs-md": "16px",
    "fs-lg": "20px",
    "fs-xl": "28px",
    "fs-2xl": "40px",
    # 간격(4의 배수)
    "sp-1": "4px",
    "sp-2": "8px",
    "sp-3": "12px",
    "sp-4": "16px",
    "sp-6": "24px",
    "sp-8": "32px",
    "sp-12": "48px",
    # 모서리 · 그림자
    "radius-sm": "4px",
    "radius-md": "8px",
    "shadow": "none",
}

# 대비 검사할 글자-바탕 짝(design.md 5절과 같음)
CONTRAST_PAIRS = [
    ("본문 글자 / 바탕", "text", "bg"),
    ("본문 글자 / 카드 면", "text", "surface"),
    ("보조 글자 / 바탕", "text-muted", "bg"),
    ("보조 글자 / 카드 면", "text-muted", "surface"),
    ("강조 글자 / 카드 면", "accent", "surface"),
    ("강조 바탕 위 글자", "on-accent", "accent"),
    ("등급 S 라벨", "on-grade-s", "grade-s"),
    ("등급 A 라벨", "on-grade-a", "grade-a"),
    ("등급 B 라벨", "on-grade-b", "grade-b"),
    ("등급 C 라벨", "on-grade-c", "grade-c"),
]

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "labs/day3/lab-d/buyer_board.csv"
OUT = ROOT / "workbench/day3/outputs/buyer_board.html"

AS_OF = "2026-09-30"
BASE_LINE = 17  # 처음 위험 선(%)

COUNTRY_KO = {
    "ARE": "아랍에미리트", "BRA": "브라질", "CHN": "중국", "DEU": "독일",
    "EGY": "이집트", "GBR": "영국", "IDN": "인도네시아", "IND": "인도",
    "JPN": "일본", "MEX": "멕시코", "MYS": "말레이시아", "NGA": "나이지리아",
    "NLD": "네덜란드", "POL": "폴란드", "SAU": "사우디아라비아", "THA": "태국",
    "TUR": "튀르키예", "TWN": "대만", "USA": "미국", "VNM": "베트남",
}


def grade_at(pd_bp: int, line_pct: int) -> str:
    """등급 규칙(C부터 검사). pd_bp = pd_30d × 10000(정수), line_pct = 선(%).

    정수로 견줘 소수 오차를 없앤다: pd ≥ t ⇔ pd_bp ≥ line_pct × 100.
    """
    t = line_pct * 100
    if pd_bp >= t:
        return "C"
    if pd_bp * 2 >= t:
        return "B"
    if pd_bp * 4 >= t:
        return "A"
    return "S"


def usd(n: float) -> str:
    return f"${n:,.0f}"


def main() -> None:
    # ── 대비 검사 ──
    low = []
    for name, fg, bg in CONTRAST_PAIRS:
        r = contrast(TOKENS[fg], TOKENS[bg])
        if r < 4.5:
            low.append(f"{name}: {r:.2f}")
    if low:
        sys.exit("대비 4.5 : 1 미만 — " + ", ".join(low))
    worst = min(contrast(TOKENS[f], TOKENS[b]) for _, f, b in CONTRAST_PAIRS)

    # ── 읽기 ──
    df = pd.read_csv(SRC, encoding="utf-8-sig")
    unknown = sorted(set(df["country_code"]) - set(COUNTRY_KO))
    if unknown:
        sys.exit(f"COUNTRY_KO 에 없는 나라 코드: {unknown}")

    df["pd_bp"] = (df["pd_30d"] * 10000).round().astype(int)
    df["grade_17"] = df["pd_bp"].apply(lambda p: grade_at(p, BASE_LINE))

    # ── 검증 출력 ──
    match = (df["grade_17"] == df["grade"]).sum()
    print(f"grade 열 일치(17% 규칙): {match}/{len(df)}")
    bad = df.loc[df["grade_17"] != df["grade"], ["buyer_id", "pd_30d", "grade", "grade_17"]]
    if len(bad):
        print("어긋난 줄:\n" + bad.to_string(index=False))

    counts = df["grade_17"].value_counts().reindex(list("SABC"), fill_value=0)
    ar_by = df.groupby("grade_17")["open_ar_usd"].sum().reindex(list("SABC"), fill_value=0)
    total_ar = int(df["open_ar_usd"].sum())
    c_ar = int(ar_by["C"])
    od = df[df["overdue_usd"] > 0]
    print("등급별 곳 수:", " · ".join(f"{g} {counts[g]}" for g in "SABC"))
    print("등급별 채권:", " · ".join(f"{g} {usd(ar_by[g])}" for g in "SABC"))
    print(f"C등급 채권: {usd(c_ar)} / 전체 {usd(total_ar)} ({c_ar / total_ar * 100:.1f}%)")
    print(f"연체: {usd(od['overdue_usd'].sum())} · {len(od)}곳")
    top = df.sort_values(["pd_bp", "buyer_id"], ascending=[False, True]).head(10)
    print("위험 상위 10:", ", ".join(top["buyer_id"]))
    reg = df.groupby("region").agg(ar=("open_ar_usd", "sum")).sort_values("ar", ascending=False)
    reg["c_ar"] = df[df["grade_17"] == "C"].groupby("region")["open_ar_usd"].sum()
    reg = reg.fillna(0)
    print("지역별 채권(전체 · C):", " / ".join(
        f"{r} {usd(v.ar)} · {usd(v.c_ar)}" for r, v in reg.iterrows()))
    print(f"대비 가장 낮은 값: {worst:.2f} : 1")

    # ── 페이지 데이터(필요한 열만, 빈칸은 null) ──
    cols = {
        "buyer_id": "id", "buyer_name": "name", "region": "region",
        "pd_bp": "pd_bp", "open_ar_usd": "ar", "overdue_usd": "overdue",
        "signal_1": "signal",
    }
    data = []
    for _, r in df.iterrows():
        row = {}
        for src, key in cols.items():
            v = r[src]
            row[key] = None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)
        row["country"] = COUNTRY_KO[r["country_code"]]
        data.append(row)
    data_json = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    root_css = "\n".join(f"  --{k}: {v};" for k, v in TOKENS.items())
    html = (TEMPLATE
            .replace("__ROOT__", root_css)
            .replace("__DATA__", data_json)
            .replace("__AS_OF__", AS_OF)
            .replace("__BASE__", str(BASE_LINE))
            .replace("__N__", str(len(df))))
    OUT.write_text(html, encoding="utf-8", newline="\n")
    print(f"썼습니다: {OUT.relative_to(ROOT)}")


TEMPLATE = r"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>바이어 리스크 한눈에</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap" rel="stylesheet">
<style>
:root {
__ROOT__
}
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body {
  background: var(--bg); color: var(--text);
  font-family: var(--font); font-size: var(--fs-md); line-height: 1.5;
  word-break: keep-all; overflow-wrap: break-word;
}
.wrap { max-width: 1136px; margin: 0 auto; padding: var(--sp-12) var(--sp-6); }
h1, h2, p { margin: 0; }
.num { font-variant-numeric: tabular-nums; white-space: nowrap; }
.muted { color: var(--text-muted); }

/* 1 머리 */
.head { display: flex; justify-content: space-between; align-items: baseline; gap: var(--sp-4); }
.head h1 { font-size: var(--fs-xl); font-weight: 700; color: var(--text); }
.head .asof { font-size: var(--fs-sm); color: var(--text-muted); }
.sub { margin-top: var(--sp-2); font-size: var(--fs-sm); color: var(--text-muted); }

section { margin-top: var(--sp-8); }
h2 { font-size: var(--fs-lg); font-weight: 700; color: var(--text); margin-bottom: var(--sp-4); }
.card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius-md); box-shadow: var(--shadow); padding: var(--sp-6);
  min-width: 0;
}

/* 2 KPI */
.kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: var(--sp-4); }
.kpi .label { font-size: var(--fs-sm); color: var(--text-muted); font-weight: 500; }
.kpi .value {
  display: block; margin-top: var(--sp-2); font-weight: 700; color: var(--text);
  font-size: var(--fs-2xl); line-height: 1.2; overflow: hidden;
}
.kpi .note { margin-top: var(--sp-2); font-size: var(--fs-sm); color: var(--text-muted); }

/* 3 · 4 등급 분포 + 슬라이더 */
.mid { display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr); gap: var(--sp-4); }
.gbar { display: flex; height: var(--sp-8); border-radius: var(--radius-sm); overflow: hidden; }
.gseg {
  display: flex; align-items: center; justify-content: flex-start; padding-left: var(--sp-2);
  font-size: var(--fs-xs); font-weight: 700; overflow: hidden; white-space: nowrap;
}
.chips { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: var(--sp-4); margin-top: var(--sp-4); }
.chip { min-width: 0; }
.badge {
  display: inline-block; padding: var(--sp-1) var(--sp-2); border-radius: var(--radius-sm);
  font-size: var(--fs-xs); font-weight: 700; line-height: 1.2;
}
.g-S { background: var(--grade-s); color: var(--on-grade-s); }
.g-A { background: var(--grade-a); color: var(--on-grade-a); }
.g-B { background: var(--grade-b); color: var(--on-grade-b); }
.g-C { background: var(--grade-c); color: var(--on-grade-c); }
.chip .cnt { margin-top: var(--sp-2); font-size: var(--fs-lg); font-weight: 700; color: var(--text); }
.chip .amt { font-size: var(--fs-sm); color: var(--text-muted); }
.rule { margin-top: var(--sp-4); font-size: var(--fs-xs); color: var(--text-muted); }

.line-now { display: flex; align-items: baseline; justify-content: space-between; gap: var(--sp-2); }
.line-now .label { font-size: var(--fs-sm); color: var(--text-muted); font-weight: 500; }
.line-now .val { font-size: var(--fs-xl); font-weight: 700; color: var(--accent); }
input[type=range] { width: 100%; margin: var(--sp-4) 0 var(--sp-1); accent-color: var(--accent); }
.ends { display: flex; justify-content: space-between; font-size: var(--fs-xs); color: var(--text-muted); }
.delta { margin-top: var(--sp-4); font-size: var(--fs-sm); color: var(--text); font-weight: 500; }

/* 5 위험 상위 10 */
.tbl-box { padding: 0; overflow: hidden; }
table { width: 100%; border-collapse: collapse; }
th, td { padding: var(--sp-3); text-align: left; vertical-align: top; border-bottom: 1px solid var(--border); }
th { font-size: var(--fs-xs); color: var(--text-muted); font-weight: 500; background: var(--surface); }
td { font-size: var(--fs-sm); color: var(--text); }
tr:last-child td { border-bottom: 0; }
th.r, td.r { text-align: right; }
td.name { font-weight: 500; }
td.sig { color: var(--text-muted); }
.cards { display: none; }
.bcard + .bcard { margin-top: var(--sp-2); }
.bcard { padding: var(--sp-4); }
.bcard .name { font-size: var(--fs-md); font-weight: 500; color: var(--text); }
.bcard .meta { margin-top: var(--sp-1); font-size: var(--fs-sm); color: var(--text-muted); }
.bcard .row { display: flex; justify-content: space-between; gap: var(--sp-2); margin-top: var(--sp-2); font-size: var(--fs-sm); color: var(--text); }
.bcard .row .muted { color: var(--text-muted); }
.bcard .sig { margin-top: var(--sp-2); font-size: var(--fs-sm); color: var(--text-muted); }

/* 6 지역별 채권 */
.reg + .reg { margin-top: var(--sp-4); }
.reg .top { display: flex; justify-content: space-between; align-items: baseline; gap: var(--sp-2); font-size: var(--fs-sm); color: var(--text); }
.reg .top .amt { color: var(--text-muted); }
.reg .top .amt b { color: var(--text); font-weight: 700; }
.track { margin-top: var(--sp-1); height: var(--sp-4); }
.track .all { height: 100%; background: var(--border); border-radius: var(--radius-sm); overflow: hidden; }
.track .c { height: 100%; background: var(--grade-c); }
.legend { margin-top: var(--sp-4); font-size: var(--fs-xs); color: var(--text-muted); display: flex; align-items: center; gap: var(--sp-2); }
.legend .sw { display: inline-block; width: var(--sp-4); height: var(--sp-3); border-radius: var(--radius-sm); }

/* 7 바닥글 */
footer { margin-top: var(--sp-8); padding-top: var(--sp-4); border-top: 1px solid var(--border); font-size: var(--fs-xs); color: var(--text-muted); }

@media (max-width: 640px) {
  .wrap { padding: var(--sp-6) var(--sp-4); }
  .head { flex-direction: column; gap: var(--sp-1); }
  section { margin-top: var(--sp-6); }
  .card { padding: var(--sp-4); }
  .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--sp-2); }
  .kpi .value { font-size: var(--fs-xl); }
  .mid { grid-template-columns: minmax(0, 1fr); }
  .chips { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .tbl-box { display: none; }
  .cards { display: block; }
}
</style>
</head>
<body>
<div class="wrap">

<header>
  <div class="head">
    <h1>바이어 리스크 한눈에</h1>
    <span class="asof num">기준일 __AS_OF__</span>
  </div>
  <p class="sub">(가상) 한빛정밀(주) 바이어 __N__곳 · 합성 데이터</p>
</header>

<section aria-label="핵심 지표">
  <div class="kpis">
    <div class="card kpi">
      <div class="label">위험 바이어(C등급)</div>
      <span class="value num fit" id="k-c-n"></span>
      <p class="note" id="k-c-n-note"></p>
    </div>
    <div class="card kpi">
      <div class="label">C등급 채권</div>
      <span class="value num fit" id="k-c-ar"></span>
      <p class="note" id="k-c-ar-note"></p>
    </div>
    <div class="card kpi">
      <div class="label">전체 채권</div>
      <span class="value num fit" id="k-ar"></span>
      <p class="note" id="k-ar-note"></p>
    </div>
    <div class="card kpi">
      <div class="label">연체 금액</div>
      <span class="value num fit" id="k-od"></span>
      <p class="note" id="k-od-note"></p>
    </div>
  </div>
</section>

<section class="mid">
  <div class="card">
    <h2>신호등 등급 분포</h2>
    <div class="gbar" id="gbar" role="img"></div>
    <div class="chips" id="chips"></div>
    <p class="rule">막대 길이는 곳 수 비율입니다. 금액은 그 등급의 채권 합입니다.</p>
  </div>
  <div class="card">
    <h2>위험 선</h2>
    <div class="line-now">
      <label class="label" for="line">위험 점수가 이 값 이상이면 C등급</label>
      <span class="val num" id="line-val"></span>
    </div>
    <input type="range" id="line" min="5" max="30" step="1" value="__BASE__" aria-describedby="delta">
    <div class="ends num"><span>5%</span><span>30%</span></div>
    <p class="delta num" id="delta"></p>
    <p class="rule">선 이상 C · 선의 절반 이상 B · 4분의 1 이상 A · 나머지 S</p>
  </div>
</section>

<section>
  <h2>위험 상위 10 — 이번 주 전화할 곳</h2>
  <div class="card tbl-box">
    <table>
      <thead>
        <tr>
          <th>바이어</th><th>나라</th><th>등급</th>
          <th class="r">위험 점수</th><th class="r">채권</th><th class="r">연체</th><th>위험 신호</th>
        </tr>
      </thead>
      <tbody id="top-body"></tbody>
    </table>
  </div>
  <div class="cards" id="top-cards"></div>
</section>

<section>
  <h2>지역별 채권</h2>
  <div class="card">
    <div id="regions"></div>
    <p class="legend"><span class="sw" style="background: var(--grade-c)"></span>지금 선에서 C등급인 채권
      <span class="sw" style="background: var(--border)"></span>나머지 채권</p>
  </div>
</section>

<footer>(가상) 합성 데이터 · 기준일 __AS_OF__ · 위험 점수는 판단을 돕는 값이고 결정은 사람이 합니다</footer>

</div>

<script>
const DATA = __DATA__;
const BASE = __BASE__;
const GRADES = ["S", "A", "B", "C"];

function gradeAt(bp, line) {            // C부터 검사(정수 비교)
  const t = line * 100;
  if (bp >= t) return "C";
  if (bp * 2 >= t) return "B";
  if (bp * 4 >= t) return "A";
  return "S";
}
const usd = n => "$" + Math.round(n).toLocaleString("en-US");
const pct1 = (a, b) => (b ? (a / b * 100) : 0).toFixed(1) + "%";
const score = bp => (bp / 100).toFixed(1) + "%";
const esc = s => s == null ? "–" : String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;"}[c]));
const signed = (n, f) => (n < 0 ? "−" : "+") + f(Math.abs(n));

function stats(line) {
  const s = { n: {S:0,A:0,B:0,C:0}, ar: {S:0,A:0,B:0,C:0} };
  for (const d of DATA) { const g = gradeAt(d.pd_bp, line); s.n[g]++; s.ar[g] += d.ar; }
  return s;
}

const TOTAL_AR = DATA.reduce((a, d) => a + d.ar, 0);
const OD = DATA.filter(d => d.overdue > 0);
const OD_SUM = OD.reduce((a, d) => a + d.overdue, 0);
const TOP = [...DATA].sort((a, b) => b.pd_bp - a.pd_bp || (a.id < b.id ? -1 : 1)).slice(0, 10);
const REGIONS = Object.entries(DATA.reduce((m, d) => (m[d.region] = (m[d.region] || 0) + d.ar, m), {}))
  .sort((a, b) => b[1] - a[1]);
const BASE_STATS = stats(BASE);

function setText(id, t) { document.getElementById(id).textContent = t; }

function render(line) {
  const s = stats(line);
  setText("line-val", line + "%");

  // 2 KPI
  setText("k-c-n", s.n.C + "곳");
  setText("k-c-n-note", "위험 점수 " + line + "% 이상");
  setText("k-c-ar", usd(s.ar.C));
  setText("k-c-ar-note", "전체 채권의 " + pct1(s.ar.C, TOTAL_AR));
  setText("k-ar", usd(TOTAL_AR));
  setText("k-ar-note", DATA.length + "곳 합계");
  setText("k-od", usd(OD_SUM));
  setText("k-od-note", "연체가 있는 곳 " + OD.length + "곳");

  // 4 처음 선과의 차이
  const dn = s.n.C - BASE_STATS.n.C, da = s.ar.C - BASE_STATS.ar.C;
  setText("delta", "처음 " + BASE + "%보다 C등급 " + signed(dn, x => x + "곳") + " · " + signed(da, usd));

  // 3 등급 분포
  const n = DATA.length;
  document.getElementById("gbar").innerHTML = GRADES.filter(g => s.n[g] > 0).map(g =>
    `<div class="gseg g-${g}" style="width:${(s.n[g] / n * 100).toFixed(4)}%" title="${g}등급 ${s.n[g]}곳">${g}</div>`).join("");
  document.getElementById("gbar").setAttribute("aria-label",
    GRADES.map(g => `${g}등급 ${s.n[g]}곳`).join(", "));
  document.getElementById("chips").innerHTML = GRADES.map(g =>
    `<div class="chip"><span class="badge g-${g}">${g}등급</span>
      <div class="cnt num">${s.n[g]}곳</div><div class="amt num">${usd(s.ar[g])}</div></div>`).join("");

  // 5 위험 상위 10
  document.getElementById("top-body").innerHTML = TOP.map(d => {
    const g = gradeAt(d.pd_bp, line);
    return `<tr><td class="name">${esc(d.name)}</td><td>${esc(d.country)}</td>
      <td><span class="badge g-${g}">${g}</span></td>
      <td class="r num">${score(d.pd_bp)}</td><td class="r num">${usd(d.ar)}</td>
      <td class="r num">${usd(d.overdue)}</td><td class="sig">${esc(d.signal)}</td></tr>`;
  }).join("");
  document.getElementById("top-cards").innerHTML = TOP.map((d, i) => {
    const g = gradeAt(d.pd_bp, line);
    return `<div class="card bcard">
      <div class="name">${i + 1}. ${esc(d.name)}</div>
      <div class="meta">${esc(d.country)} · ${esc(d.region)}</div>
      <div class="row"><span><span class="badge g-${g}">${g}</span></span><span class="num">위험 점수 ${score(d.pd_bp)}</span></div>
      <div class="row"><span class="muted">채권</span><span class="num">${usd(d.ar)}</span></div>
      <div class="row"><span class="muted">연체</span><span class="num">${usd(d.overdue)}</span></div>
      <div class="sig">${esc(d.signal)}</div></div>`;
  }).join("");

  // 6 지역별 채권
  const max = REGIONS[0][1];
  document.getElementById("regions").innerHTML = REGIONS.map(([r, ar]) => {
    const c = DATA.filter(d => d.region === r && gradeAt(d.pd_bp, line) === "C").reduce((a, d) => a + d.ar, 0);
    return `<div class="reg"><div class="top"><span>${esc(r)}</span>
      <span class="amt num"><b>${usd(ar)}</b> · C ${usd(c)}</span></div>
      <div class="track"><div class="all" style="width:${(ar / max * 100).toFixed(4)}%">
      <div class="c" style="width:${(ar ? c / ar * 100 : 0).toFixed(4)}%"></div></div></div></div>`;
  }).join("");

  fit();
}

// 숫자는 한 줄 — 칸보다 길면 글자를 한 단계씩 줄인다
const STEPS = ["--fs-2xl", "--fs-xl", "--fs-lg", "--fs-md"];
const phone = window.matchMedia("(max-width: 640px)");
function fit() {
  for (const el of document.querySelectorAll(".fit")) {
    let i = phone.matches ? 1 : 0;
    el.style.fontSize = `var(${STEPS[i]})`;
    while (el.scrollWidth > el.clientWidth && i < STEPS.length - 1) {
      i++; el.style.fontSize = `var(${STEPS[i]})`;
    }
  }
}

const slider = document.getElementById("line");
slider.addEventListener("input", () => render(Number(slider.value)));
window.addEventListener("resize", fit);
if (document.fonts && document.fonts.ready) document.fonts.ready.then(fit);
render(Number(slider.value));
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
