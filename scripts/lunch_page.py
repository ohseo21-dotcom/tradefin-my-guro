"""3일차 실습 C: 한빛식당(가상) '밥 예보' 페이지 만들기.

실행: uv run python scripts/lunch_page.py
입력: workbench/day3/outputs/lunch_clean.csv (깨끗한 표) · labs/day3/lab-c/nutritionist_memo.md (믿음 글, 읽기만)
출력: workbench/day3/outputs/hanbit_lunch.html (파일 하나, 데이터는 페이지 안 JSON, fetch 없음)

지금 들어 있는 구역: 머리 · 영양사님 감 검증(안내서 5절).
숫자는 모두 이 스크립트가 계산한다(같은 입력이면 같은 페이지 — 시각 · 난수 없음).
"""
import html
import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
CLEAN = Path("workbench/day3/outputs/lunch_clean.csv")
MEMO = Path("labs/day3/lab-c/nutritionist_memo.md")
OUT = Path("workbench/day3/outputs/hanbit_lunch.html")

THRESHOLD = 2.0  # 100명당 2명 — 사람이 정한 선
ACCENT, WARN, GRAY = "#1d5fd1", "#c8362f", "#8a9099"

df = pd.read_csv(CLEAN, encoding="utf-8-sig", keep_default_na=False)
df["최고기온"] = pd.to_numeric(df["최고기온"], errors="coerce")  # 빈칸 → NaN
df["per100"] = df["식수"] / df["출근예정"] * 100
PERIOD = (df["날짜"].min(), df["날짜"].max())

# ---------- 믿음 글(메모에서 그대로) ----------
memo = MEMO.read_text(encoding="utf-8")
BELIEF_TEXT = {}
for m in re.finditer(r"^(\d)\. (.+)$", memo, flags=re.M):
    BELIEF_TEXT[int(m.group(1))] = m.group(2).replace("**", "").strip()
assert len(BELIEF_TEXT) == 5, BELIEF_TEXT

# ---------- 감 검증 계산 ----------
# 비교 대상: 행사 없고 월급날 아닌 날. 100명당 식수는 날마다 계산해 평균.
base = df[(df["행사"] == "") & (df["월급날"] == 0)]


def grp(sub, label):
    return {"label": label, "value": round(float(sub["per100"].mean()), 1),
            "raw": float(sub["per100"].mean()), "days": int(len(sub))}


def judge(diff_in_belief_direction):
    """믿음 방향의 차이(양수 = 믿음대로)."""
    if diff_in_belief_direction >= THRESHOLD:
        return "맞음"
    if diff_in_belief_direction <= -THRESHOLD:
        return "틀림"
    return "반만"


cards = []

# 믿음 1: 비 오는 날이 맑은 날보다 많다
a, b = grp(base[base["날씨"] == "비"], "비 오는 날"), grp(base[base["날씨"] == "맑음"], "맑은 날")
d = a["raw"] - b["raw"]
cards.append({"no": 1, "groups": [a, b], "diff": round(d, 1), "verdict": judge(d),
              "how": "비 오는 날 − 맑은 날"})

# 믿음 2: 금요일이 월–목보다 적다
a, b = grp(base[base["요일"] == "금"], "금요일"), grp(base[base["요일"].isin(list("월화수목"))], "월–목")
d = b["raw"] - a["raw"]
cards.append({"no": 2, "groups": [a, b], "diff": round(a["raw"] - b["raw"], 1), "verdict": judge(d),
              "how": "금요일 − 월–목"})

# 믿음 3: 돈가스가 1등
menu = (base.groupby("메인메뉴")["per100"].agg(["mean", "size"])
        .sort_values("mean", ascending=False))
menu_groups = [{"label": k, "value": round(float(r["mean"]), 1), "raw": float(r["mean"]),
                "days": int(r["size"])} for k, r in menu.iterrows()]
top, second = menu_groups[0], menu_groups[1]
don = next(g for g in menu_groups if g["label"] == "돈가스")
if top["label"] == "돈가스":
    v3 = "맞음" if top["raw"] - second["raw"] >= THRESHOLD else "반만"
    d3 = top["raw"] - second["raw"]
    how3 = f"돈가스(1등) − 2등 {second['label']}"
else:
    d3 = don["raw"] - top["raw"]
    v3 = "반만" if abs(d3) < THRESHOLD else "틀림"
    how3 = f"돈가스 − 1등 {top['label']}"
cards.append({"no": 3, "groups": menu_groups, "diff": round(d3, 1), "verdict": v3, "how": how3,
              "rank": next(i + 1 for i, g in enumerate(menu_groups) if g["label"] == "돈가스")})

# 믿음 4: 31도 이상이면 25도 이상 31도 미만보다 적다
t = base["최고기온"]
a = grp(base[t >= 31], "31도 이상")
b = grp(base[(t >= 25) & (t < 31)], "25도 이상 31도 미만")
d = b["raw"] - a["raw"]
cards.append({"no": 4, "groups": [a, b], "diff": round(a["raw"] - b["raw"], 1), "verdict": judge(d),
              "how": "31도 이상 − 25–31도", "hot_days": a["days"]})

# 믿음 5: 월요일이 화–목보다 적다
a, b = grp(base[base["요일"] == "월"], "월요일"), grp(base[base["요일"].isin(list("화수목"))], "화–목")
d = b["raw"] - a["raw"]
cards.append({"no": 5, "groups": [a, b], "diff": round(a["raw"] - b["raw"], 1), "verdict": judge(d),
              "how": "월요일 − 화–목"})

# 메모에 없던 규칙: 월급날
a = grp(df[df["월급날"] == 1], "월급날")
b = grp(base, "보통 날")
d = a["raw"] - b["raw"]
payday = {"no": 0, "groups": [a, b], "diff": round(d, 1),
          "verdict": "차이 있음" if abs(d) >= THRESHOLD else "차이 작음", "how": "월급날 − 보통 날"}

for c in cards:
    c["text"] = BELIEF_TEXT[c["no"]]
payday["text"] = "월급날에는 밖에서 드시는 분이 많을까? (메모에 없던 규칙 — 데이터에서 찾음)"

DATA = {"period": PERIOD, "rows": int(len(df)), "base_days": int(len(base)),
        "threshold": THRESHOLD, "beliefs": cards, "payday": payday,
        "colors": {"accent": ACCENT, "warn": WARN, "gray": GRAY}}

# ---------- HTML ----------
BADGE = {"맞음": "b-ok", "반만": "b-half", "틀림": "b-bad", "차이 있음": "b-info", "차이 작음": "b-half"}
esc = html.escape


def fmt_diff(x):
    return f"{x:+.1f}명"


def card_html(c, idx, extra_title=None):
    title = extra_title or f"믿음 {c['no']}"
    nums = "".join(
        f'<div class="num"><span class="nlabel">{esc(g["label"])}</span>'
        f'<span class="nval">{g["value"]:.1f}</span><span class="ndays">{g["days"]}일</span></div>'
        for g in c["groups"][:2]) if c["no"] != 3 else (
        f'<div class="num"><span class="nlabel">1등 {esc(c["groups"][0]["label"])}</span>'
        f'<span class="nval">{c["groups"][0]["value"]:.1f}</span><span class="ndays">{c["groups"][0]["days"]}일</span></div>'
        f'<div class="num"><span class="nlabel">돈가스 ({c["rank"]}등)</span>'
        f'<span class="nval">{next(g for g in c["groups"] if g["label"] == "돈가스")["value"]:.1f}</span>'
        f'<span class="ndays">{next(g for g in c["groups"] if g["label"] == "돈가스")["days"]}일</span></div>')
    note = f'{esc(c["how"])} = {fmt_diff(c["diff"])}'
    if c.get("hot_days") is not None:
        note += f' · 31도 이상인 날 {c["hot_days"]}일'
    h = 300 if c["no"] == 3 else 120
    return f"""
<article class="card">
  <div class="card-top"><span class="tag">{esc(title)}</span><span class="badge {BADGE[c['verdict']]}">{esc(c['verdict'])}</span></div>
  <p class="quote">{esc(c['text'])}</p>
  <div class="nums">{nums}</div>
  <div class="chart" style="height:{h}px"><canvas id="ch{idx}"></canvas></div>
  <p class="note">{note}</p>
</article>"""


belief_cards = "".join(card_html(c, i) for i, c in enumerate(cards))
belief_cards += card_html(payday, len(cards), extra_title="메모에 없던 규칙")

data_json = json.dumps(DATA, ensure_ascii=False).replace("</", "<\\/")

PAGE = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>한빛식당 밥 예보</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap" rel="stylesheet">
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<style>
  :root {{ --bg:#f4f5f7; --card:#ffffff; --ink:#1c1f24; --sub:#5b616b; --line:#e3e6ea;
          --accent:{ACCENT}; --warn:{WARN}; --gray:{GRAY}; }}
  * {{ box-sizing:border-box; }}
  html,body {{ margin:0; background:var(--bg); color:var(--ink); }}
  body {{ font-family:'Noto Sans KR',sans-serif; font-size:16px; line-height:1.6;
         word-break:keep-all; overflow-wrap:break-word; }}
  .wrap {{ max-width:1080px; margin:0 auto; padding:24px 16px 48px; }}
  header.top {{ padding:8px 0 20px; border-bottom:1px solid var(--line); margin-bottom:28px; }}
  header.top h1 {{ margin:0 0 6px; font-size:30px; letter-spacing:-0.5px; }}
  header.top p {{ margin:0; color:var(--sub); font-size:15px; }}
  section h2 {{ font-size:22px; margin:0 0 4px; }}
  section .lead {{ margin:0 0 16px; color:var(--sub); font-size:15px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(min(100%, 320px), 1fr)); gap:16px; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:18px;
          display:flex; flex-direction:column; gap:10px; min-width:0; }}
  .card-top {{ display:flex; justify-content:space-between; align-items:center; gap:8px; }}
  .tag {{ font-size:14px; font-weight:700; color:var(--sub); }}
  .badge {{ font-size:14px; font-weight:700; padding:2px 12px; border-radius:999px; color:#fff; white-space:nowrap; }}
  .b-ok {{ background:var(--accent); }} .b-bad {{ background:var(--warn); }}
  .b-half {{ background:var(--gray); }} .b-info {{ background:var(--ink); }}
  .quote {{ margin:0; font-size:16px; font-weight:500; }}
  .nums {{ display:grid; grid-template-columns:1fr 1fr; gap:8px; }}
  .num {{ background:var(--bg); border-radius:8px; padding:8px 10px; display:flex; flex-direction:column; min-width:0; }}
  .nlabel {{ font-size:14px; color:var(--sub); }}
  .nval {{ font-size:26px; font-weight:700; line-height:1.2; }}
  .ndays {{ font-size:14px; color:var(--sub); }}
  .chart {{ position:relative; width:100%; }}
  .note {{ margin:0; font-size:14px; color:var(--sub); }}
  .legend {{ font-size:14px; color:var(--sub); margin:12px 0 0; }}
</style>
</head>
<body>
<div class="wrap">
<header class="top">
  <h1>한빛식당 밥 예보</h1>
  <p>(가상) 한빛정밀(주) 본사 구내식당 · 기록 기간 {PERIOD[0]} ~ {PERIOD[1]} · 만든 사람 총무팀 최 대리(가상)</p>
</header>

<section id="belief">
  <h2>영양사님 감 검증</h2>
  <p class="lead">정 영양사님(가상)의 믿음 다섯 가지를 기록으로 확인했습니다. 출근 인원이 다른 날도 견줄 수 있게
  <b>출근 100명당 식수</b>(식수 ÷ 출근예정 × 100, 날마다 계산해 평균)로 비교하고, 행사가 없고 월급날이 아닌 날 {len(base)}일만 썼습니다.</p>
  <div class="grid">{belief_cards}
  </div>
  <p class="legend">판정: 100명당 {THRESHOLD:g}명 이상 차이 나면 '차이 있음'(사람이 정한 선). 믿음대로면 맞음 · {THRESHOLD:g}명보다 작으면 반만 · 반대면 틀림.
  메뉴(믿음 3)는 돈가스가 1등이고 2등보다 {THRESHOLD:g}명 이상 많으면 맞음.</p>
</section>
</div>

<script type="application/json" id="page-data">{data_json}</script>
<script>
(function () {{
  const D = JSON.parse(document.getElementById('page-data').textContent);
  const C = D.colors;
  Chart.defaults.font.family = "'Noto Sans KR', sans-serif";
  Chart.defaults.font.size = 14;
  const all = D.beliefs.concat([D.payday]);
  all.forEach(function (c, i) {{
    const el = document.getElementById('ch' + i);
    if (!el) return;
    const labels = c.groups.map(function (g) {{ return g.label; }});
    const vals = c.groups.map(function (g) {{ return g.value; }});
    const colors = c.groups.map(function (g, j) {{
      if (c.no === 3) return g.label === '돈가스' ? C.accent : '#c9ced6';
      return j === 0 ? C.accent : '#c9ced6';
    }});
    new Chart(el, {{
      type: 'bar',
      data: {{ labels: labels, datasets: [{{ data: vals, backgroundColor: colors, borderRadius: 4, barThickness: c.no === 3 ? 14 : 22 }}] }},
      options: {{
        indexAxis: 'y', responsive: true, maintainAspectRatio: false, animation: false,
        plugins: {{ legend: {{ display: false }},
                   tooltip: {{ callbacks: {{ label: function (t) {{ return '100명당 ' + t.parsed.x.toFixed(1) + '명'; }} }} }} }},
        scales: {{ x: {{ min: 40, grid: {{ color: '#eceef1' }} }}, y: {{ grid: {{ display: false }} }} }}
      }}
    }});
  }});
}})();
</script>
</body>
</html>
"""

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(PAGE, encoding="utf-8")

# ---------- 화면 요약 ----------
print(f"기록 기간 {PERIOD[0]} ~ {PERIOD[1]} · 전체 {len(df)}일 · 비교 대상(행사 없음 · 월급날 아님) {len(base)}일")
for c in cards:
    g = c["groups"]
    if c["no"] == 3:
        print(f"믿음 3: " + " > ".join(f"{x['label']} {x['value']:.1f}({x['days']}일)" for x in g)
              + f" | {c['how']} = {c['diff']:+.1f} → {c['verdict']}")
    else:
        extra = f" · 31도 이상 {c['hot_days']}일" if c.get("hot_days") is not None else ""
        print(f"믿음 {c['no']}: {g[0]['label']} {g[0]['value']:.1f}({g[0]['days']}일) vs "
              f"{g[1]['label']} {g[1]['value']:.1f}({g[1]['days']}일) | 차이 {c['diff']:+.1f}{extra} → {c['verdict']}")
g = payday["groups"]
print(f"월급날: {g[0]['label']} {g[0]['value']:.1f}({g[0]['days']}일) vs {g[1]['label']} {g[1]['value']:.1f}({g[1]['days']}일)"
      f" | 차이 {payday['diff']:+.1f} → {payday['verdict']}")
print("작성:", OUT.as_posix())
