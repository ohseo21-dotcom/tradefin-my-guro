"""3일차 실습 C: 한빛식당(가상) '밥 예보' 페이지 만들기.

실행: uv run python scripts/lunch_page.py
입력: workbench/day3/outputs/lunch_clean.csv (깨끗한 표) · labs/day3/lab-c/nutritionist_memo.md (믿음 글, 읽기만)
출력: workbench/day3/outputs/hanbit_lunch.html (파일 하나, 데이터는 페이지 안 JSON, fetch 없음)

지금 들어 있는 구역: 머리 · 영양사님 감 검증(안내서 5절).
숫자는 모두 이 스크립트가 계산한다(같은 입력이면 같은 페이지 — 시각 · 난수 없음).
"""
import html
import json
import math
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
INK, FORMULA, NEUTRAL, GRID = "#1c1f24", "#4b5260", "#b9bec6", "#eceef1"  # 무채색(글자 · 공식 · 막대 · 격자)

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

# ---------- 예보관 시험(안내서 7절) ----------
SPLIT = "2026-09-14"
MARGIN = 10          # AI 준비 = 예보 + 10
COST = 4500          # 1인분 원가(가정)
CAT = ["요일", "날씨", "메인메뉴", "행사"]
FEAT = ["요일", "날씨", "최고기온", "메인메뉴", "행사", "월급날", "출근예정"]

train = df[df["날짜"] < SPLIT].copy()
test = df[df["날짜"] >= SPLIT].copy()
TEMP_FILL = float(train["최고기온"].median())  # 빈칸은 배우는 기간의 가운데 값


def to_X(frame, columns=None):
    f = frame[FEAT].copy()
    f["최고기온"] = f["최고기온"].fillna(TEMP_FILL)
    f["행사"] = f["행사"].replace("", "없음")
    X = pd.get_dummies(f, columns=CAT).astype(float)  # drop_first 없이
    if columns is not None:
        X = X.reindex(columns=columns, fill_value=0.0)  # 배울 때와 같은 열, 없는 열은 0
    return X


X_tr = to_X(train)
COLUMNS = list(X_tr.columns)
X_te = to_X(test, COLUMNS)
y_tr, y_te = train["식수"].astype(float), test["식수"].astype(float)

from lightgbm import LGBMRegressor  # noqa: E402
from sklearn.linear_model import LinearRegression  # noqa: E402

models = {
    "선형 회귀": LinearRegression(),
    "LightGBM": LGBMRegressor(n_estimators=300, learning_rate=0.05, num_leaves=15,
                              min_child_samples=5, random_state=42, verbose=-1),
}
preds, mae = {}, {}
for name, mdl in models.items():
    mdl.fit(X_tr, y_tr)
    preds[name] = mdl.predict(X_te)
    mae[name] = float(abs(preds[name] - y_te.values).mean())
OUR = min(mae, key=mae.get)
OUR_MODEL = models[OUR]


def half_up(x):
    return int(math.floor(x + 0.5))


MULT = {"돈가스": 1.1, "카레": 1.1, "샐러드": 0.9}


def formula(day, wd, menu_name):
    """그날 전 같은 요일 실제 식수 4개(깨끗한 표, 가까운 날부터)의 평균 × 메뉴 배수."""
    prev = df[(df["날짜"] < day) & (df["요일"] == wd)].sort_values("날짜").tail(4)
    return float(prev["식수"].mean()) * MULT.get(menu_name, 1.0), prev["날짜"].tolist()


rows_t = []
for i, (_, r) in enumerate(test.iterrows()):
    f_raw, f_days = formula(r["날짜"], r["요일"], r["메인메뉴"])
    ai_fc = half_up(float(preds[OUR][i]))
    ai_prep = ai_fc + MARGIN
    f_prep = half_up(f_raw)
    act = int(r["식수"])
    rows_t.append({
        "date": r["날짜"], "wd": r["요일"], "menu": r["메인메뉴"], "weather": r["날씨"],
        "event": r["행사"], "payday": int(r["월급날"]), "actual": act,
        "ai_raw": round(float(preds[OUR][i]), 1), "ai": ai_fc, "ai_prep": ai_prep,
        "f_raw": round(f_raw, 1), "f_prep": f_prep,
        "ai_left": max(ai_prep - act, 0), "ai_short": max(act - ai_prep, 0),
        "f_left": max(f_prep - act, 0), "f_short": max(act - f_prep, 0),
    })


def summary(prefix, err):
    left = sum(r[f"{prefix}_left"] for r in rows_t)
    short = sum(r[f"{prefix}_short"] for r in rows_t)
    return {"mae": round(err, 1), "left": left, "left_won": left * COST, "short": short,
            "short_days": sum(1 for r in rows_t if r[f"{prefix}_short"] > 0)}


f_mae = float(sum(abs(formula(r["날짜"], r["요일"], r["메인메뉴"])[0] - r["식수"])
                  for _, r in test.iterrows()) / len(test))
TEST = {
    "split": SPLIT, "train_days": int(len(train)), "test_days": int(len(test)),
    "mae": {k: round(v, 1) for k, v in mae.items()}, "our": OUR,
    "ai": summary("ai", mae[OUR]), "formula": summary("f", f_mae),
    "rows": rows_t, "margin": MARGIN, "cost": COST,
    "events": {"2026-09-23": "9/23 추석 연휴 전날 · 돈가스", "2026-09-30": "9/30 비 오는 수요일 · 카레"},
}

# ---------- 다음 주 예보(안내서 8절) ----------
PLAN = Path("labs/day3/lab-c/next_week_plan.csv")
plan = pd.read_csv(PLAN, encoding="utf-8-sig", dtype=str, keep_default_na=False)
nw = pd.DataFrame({
    "날짜": plan["날짜"], "요일": plan["요일"], "날씨": plan["날씨예보"],
    "최고기온": pd.to_numeric(plan["최고기온예보"], errors="coerce"),
    "메인메뉴": plan["메인메뉴"], "행사": plan["행사"],
    "월급날": (plan["월급날"].str.strip() == "Y").astype(int),
    "출근예정": plan["출근예정"].astype(int),
})
nw_pred = OUR_MODEL.predict(to_X(nw, COLUMNS))  # 배울 때와 같은 열 · 같은 빈칸 처리

b1, b2 = cards[0], cards[1]
menu_rank = {g["label"]: (i + 1, g["value"]) for i, g in enumerate(cards[2]["groups"])}
n_menu = len(menu_rank)


def comment(r, fc, f_prep):
    hints = []
    if r["월급날"] == 1:
        hints.append(f"월급날은 보통 날보다 출근 100명당 {abs(payday['diff']):.1f}명 적게 오셨습니다")
    if r["행사"]:
        hints.append(f"{r['행사']} 날이라 출근예정이 {r['출근예정']}명입니다")
    if r["날씨"] == "비":
        hints.append(f"비 오는 날은 맑은 날보다 100명당 {b1['diff']:.1f}명 더 오셨습니다")
    if r["요일"] == "금" and r["월급날"] == 0:
        hints.append(f"금요일은 월–목보다 100명당 {abs(b2['diff']):.1f}명 적었습니다")
    rk = menu_rank.get(r["메인메뉴"])
    if rk and (rk[0] <= 2 or rk[0] >= n_menu - 1):
        hints.append(f"{r['메인메뉴']}는 메뉴 {n_menu}개 중 {rk[0]}등(100명당 {rk[1]:.1f}명)입니다")
    d = fc - f_prep
    if d == 0:
        tail = f"영양사님 공식({f_prep}인분)과 같게 봤습니다."
    else:
        tail = f"영양사님 공식({f_prep}인분)보다 {abs(d)}명 {'많게' if d > 0 else '적게'} 봤습니다."
    head = f"영양사님, {r['요일']}요일 · {r['날씨']} · {r['메인메뉴']}입니다."
    return " ".join([head] + [h + "." for h in hints[:2]] + [tail])


next_rows = []
for i, (_, r) in enumerate(nw.iterrows()):
    fc = half_up(float(nw_pred[i]))
    f_raw, f_days = formula(r["날짜"], r["요일"], r["메인메뉴"])
    f_prep = half_up(f_raw)
    next_rows.append({
        "date": r["날짜"], "wd": r["요일"], "weather": r["날씨"], "temp": float(r["최고기온"]),
        "menu": r["메인메뉴"], "event": r["행사"], "payday": int(r["월급날"]), "att": int(r["출근예정"]),
        "raw": round(float(nw_pred[i]), 1), "fc": fc, "prep": fc + MARGIN,
        "f_raw": round(f_raw, 1), "f_prep": f_prep, "f_days": f_days,
        "comment": comment(r, fc, f_prep),
    })
i_max = max(range(len(next_rows)), key=lambda i: next_rows[i]["fc"])
i_min = min(range(len(next_rows)), key=lambda i: next_rows[i]["fc"])
for i, r in enumerate(next_rows):
    r["mark"] = "이번 주 가장 많은 날" if i == i_max else ("이번 주 가장 적은 날" if i == i_min else "")
NEXT = {"our": OUR, "margin": MARGIN, "rows": next_rows}

DATA = {"period": PERIOD, "rows": int(len(df)), "base_days": int(len(base)),
        "threshold": THRESHOLD, "beliefs": cards, "payday": payday, "test": TEST, "next": NEXT,
        "colors": {"accent": ACCENT, "warn": WARN, "gray": GRAY, "ink": INK, "formula": FORMULA,
                   "neutral": NEUTRAL, "grid": GRID, "sub": "#5b616b"}}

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

# ---------- 예보 성적표 HTML ----------
T = TEST
other = next(k for k in mae if k != OUR)
model_cards = "".join(
    f'<div class="mcard{" chosen" if k == OUR else ""}"><span class="nlabel">{esc(k)}</span>'
    f'<span class="big">{T["mae"][k]:.1f}<small>인분</small></span>'
    f'<span class="ndays">{"우리 예보관으로 고름" if k == OUR else "고르지 않음"}</span></div>'
    for k in models)
ev_notes = ""
for d, label in T["events"].items():
    r = next((x for x in T["rows"] if x["date"] == d), None)
    if r:
        ev_notes += (f'<li><b>{esc(label)}</b> — 실제 {r["actual"]}명 · AI 예보 {r["ai"]}명(준비 {r["ai_prep"]}) · '
                     f'영양사님 공식 {r["f_prep"]}인분</li>')
A, F = T["ai"], T["formula"]


def vs_card(title, ai_main, f_main, ai_sub="", f_sub=""):
    return f"""
<article class="card">
  <div class="card-top"><span class="tag">{esc(title)}</span></div>
  <div class="nums">
    <div class="num"><span class="nlabel">AI ({esc(OUR)})</span><span class="nval ai-val">{ai_main}</span><span class="ndays">{ai_sub}</span></div>
    <div class="num"><span class="nlabel">영양사님 공식</span><span class="nval f-val">{f_main}</span><span class="ndays">{f_sub}</span></div>
  </div>
</article>"""


score_cards = (
    vs_card("하루 평균 몇 인분 차이", f'{A["mae"]:.1f}인분', f'{F["mae"]:.1f}인분', "예보와 실제", "공식과 실제")
    + vs_card("남은 밥(20일 합)", f'{A["left"]:,}인분', f'{F["left"]:,}인분',
              f'{A["left_won"]:,}원', f'{F["left_won"]:,}원')
    + vs_card("모자란 밥 = 컵라면을 드신 분", f'{A["short"]:,}인분', f'{F["short"]:,}인분',
              f'모자란 날 {A["short_days"]}일', f'모자란 날 {F["short_days"]}일'))

SCORE_SECTION = f"""
<section id="score">
  <h2>예보 성적표</h2>
  <p class="lead">{T['split']} 전 {T['train_days']}일로 배우고, 그 뒤 {T['test_days']}일(배울 때 쓰지 않은 날)로 시험했습니다.
  성적은 하루 평균 몇 인분 차이(작을수록 잘 맞힘)입니다.</p>
  <div class="mgrid">{model_cards}</div>
  <p class="callout">복잡한 쪽이 늘 이기지는 않는다 — 시험으로 고른다. (예보관 설정은 모두 같은 결과를 보려고 고정)</p>
  <div class="card" style="margin-top:16px">
    <div class="card-top"><span class="tag">시험 {T['test_days']}일 — 실제 · 우리 예보관 · 영양사님 공식</span></div>
    <div class="chart" style="height:300px"><canvas id="ch-test"></canvas></div>
    <ul class="evlist">{ev_notes}</ul>
  </div>
  <p class="lead" style="margin-top:16px">AI 준비 = 예보 + {T['margin']}인분, 영양사님 준비 = 공식. 1인분 원가 {T['cost']:,}원(가정).</p>
  <div class="grid">{score_cards}
  </div>
</section>
"""

# ---------- 다음 주 예보 HTML ----------
CAUTION_GAP = 20  # 예보와 공식이 이 인원 이상 다르면 '주의' 칩(화면 표시용 선, 계산은 그대로)


_CLOUD = "M5.5 14h9a3 3 0 0 0 .4-5.97A4.5 4.5 0 0 0 6.3 7.7 3.2 3.2 0 0 0 5.5 14z"


def wx_icon(weather):
    """날씨 칩 안의 작은 그림(이모지 아님, 인라인 SVG). 움직임은 CSS가 맡고 칩 크기 안에서만."""
    if weather == "맑음":
        rays = "".join(
            f'<line x1="{10 + 5.6 * math.cos(a):.2f}" y1="{10 + 5.6 * math.sin(a):.2f}" '
            f'x2="{10 + 8 * math.cos(a):.2f}" y2="{10 + 8 * math.sin(a):.2f}"/>'
            for a in [k * math.pi / 4 for k in range(8)])
        body = (f'<g class="wx-sun" stroke="currentColor" stroke-width="1.6" stroke-linecap="round">'
                f'<circle cx="10" cy="10" r="3.4" fill="currentColor" stroke="none"/>{rays}</g>')
    elif weather == "흐림":
        body = f'<path class="wx-cloud" d="{_CLOUD}" fill="currentColor"/>'
    elif weather == "비":
        drops = "".join(
            f'<line class="wx-drop" style="animation-delay:{d}s" x1="{x}" y1="12.5" x2="{x - 0.6}" y2="14.5"/>'
            for x, d in [(7.5, 0), (10.5, 0.35), (13.5, 0.7)])
        body = (f'<path d="{_CLOUD}" fill="currentColor" transform="translate(0,-4.5)"/>'
                f'<g stroke="currentColor" stroke-width="1.5" stroke-linecap="round">{drops}</g>')
    elif weather == "눈":
        flakes = "".join(f'<circle class="wx-drop" style="animation-delay:{d}s" cx="{x}" cy="13" r="1.1"/>'
                         for x, d in [(7.5, 0), (10.5, 0.4), (13.5, 0.8)])
        body = f'<path d="{_CLOUD}" fill="currentColor" transform="translate(0,-4.5)"/><g fill="currentColor">{flakes}</g>'
    else:
        return ""
    return f'<svg class="wx" viewBox="0 0 20 20" aria-hidden="true">{body}</svg>'


def day_card(r, i=0):
    chips = [("날씨", f'{r["weather"]} {r["temp"]:g}도'), ("메뉴", r["menu"])]
    if r["event"]:
        chips.append(("행사", r["event"]))
    if r["payday"]:
        chips.append(("일정", "월급날"))
    chip_html = "".join(
        f'<span class="chip"><span class="ck">{esc(k)}</span>{wx_icon(r["weather"]) if k == "날씨" else ""}{esc(v)}</span>'
        for k, v in chips)
    gap = r["fc"] - r["f_prep"]
    if abs(gap) >= CAUTION_GAP:
        chip_html += (f'<span class="chip chip-warn"><span class="ck">주의</span>'
                      f'공식보다 {abs(gap)}명 {"많음" if gap > 0 else "적음"}</span>')
    cls = " is-max" if r["mark"].endswith("많은 날") else (" is-min" if r["mark"].endswith("적은 날") else "")
    mark = f'<span class="mark">{esc(r["mark"].replace("이번 주 ", ""))}</span>' if r["mark"] else ""
    md = r["date"][5:].replace("-", "/").lstrip("0")
    return f"""
<article class="day{cls}" style="--i:{i}">
  <div class="day-top"><span class="dname">{esc(md)} ({esc(r['wd'])})</span>{mark}</div>
  <div class="prep-big"><span class="roll" data-from="{r['f_prep']}" data-to="{r['prep']}">{r['prep']}</span><small>인분 준비</small></div>
  <div class="fc-mid">예보 <span class="roll" data-from="{r['f_prep']}" data-to="{r['fc']}">{r['fc']}</span>명</div>
  <div class="fprep">영양사님 공식이면 {r['f_prep']}인분</div>
  <div class="chips">{chip_html}</div>
  <p class="cmt">{esc(r['comment'])}</p>
</article>"""


NEXT_SECTION = f"""
<section id="next">
  <h2>다음 주 예보</h2>
  <p class="lead">{next_rows[0]['date']} ~ {next_rows[-1]['date']} 계획을 시험에서 이긴 우리 예보관({esc(OUR)})에게 물었습니다.
  준비 = 예보 + {MARGIN}인분. 준비량은 영양사님이 정합니다.</p>
  <div class="week">{"".join(day_card(r, i) for i, r in enumerate(next_rows))}
  </div>
</section>
"""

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
          --accent:{ACCENT}; --warn:{WARN}; --gray:{GRAY}; --formula:{FORMULA}; }}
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
  section + section {{ margin-top:40px; }}
  .mgrid {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
  .mcard {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px 16px;
           display:flex; flex-direction:column; min-width:0; }}
  .mcard.chosen {{ border:2px solid var(--accent); }}
  .mcard.chosen .ndays {{ color:var(--accent); font-weight:700; }}
  .big {{ font-size:32px; font-weight:700; line-height:1.2; }}
  .big small {{ font-size:16px; font-weight:500; margin-left:4px; color:var(--sub); }}
  .callout {{ margin:12px 0 0; font-size:15px; font-weight:500; }}
  .evlist {{ margin:0; padding-left:18px; font-size:14px; color:var(--sub); }}
  .evlist li::marker {{ color:var(--warn); }}
  /* 색의 뜻: 강조(파랑) = AI · 많은/적은 날 표시 | 경고(빨강) = 주의 · 틀림 | 진회색 = 영양사님 공식 · 실제 */
  .week {{ display:grid; grid-template-columns:1fr; grid-auto-rows:1fr; gap:12px; }}
  @media (min-width: 960px) {{ .week {{ grid-template-columns:repeat(5, 1fr); }} }}
  .day {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:16px;
         display:flex; flex-direction:column; gap:4px; min-width:0; height:100%; }}
  .day.is-max {{ border:2px solid var(--accent); }}
  .day.is-min {{ border:2px dashed var(--accent); }}
  .day-top {{ display:flex; justify-content:space-between; align-items:center; gap:6px; min-height:28px; }}
  .dname {{ font-weight:500; font-size:15px; color:var(--sub); }}
  .mark {{ font-size:14px; font-weight:700; padding:0 10px; border-radius:999px; white-space:nowrap;
          color:#fff; background:var(--accent); border:1.5px solid var(--accent); }}
  .is-min .mark {{ color:var(--accent); background:#fff; }}
  .prep-big {{ font-size:48px; font-weight:700; line-height:1.05; letter-spacing:-1.5px; color:var(--accent); margin-top:4px; }}
  .prep-big small {{ font-size:16px; font-weight:500; letter-spacing:0; margin-left:4px; color:var(--sub); }}
  .fc-mid {{ font-size:20px; font-weight:700; color:var(--ink); }}
  .fprep {{ font-size:14px; color:var(--formula); }}
  .chips {{ display:flex; flex-wrap:wrap; gap:6px; margin-top:8px; }}
  .chip {{ display:inline-flex; align-items:center; gap:6px; font-size:14px; line-height:1.6; color:var(--ink);
          background:var(--bg); border:1px solid var(--line); border-radius:6px; padding:0 8px; }}
  .chip .ck {{ font-size:14px; color:var(--sub); padding-right:6px; border-right:1px solid var(--line); }}
  .chip-warn {{ color:var(--warn); background:#fff; border-color:var(--warn); font-weight:500; }}
  .chip-warn .ck {{ color:var(--warn); border-color:var(--warn); }}
  .cmt {{ margin:auto 0 0; padding-top:10px; border-top:1px solid var(--line); font-size:14px; color:var(--sub); line-height:1.55; }}
  .ai-val {{ color:var(--accent); }}
  .f-val {{ color:var(--formula); }}
  .roll {{ font-variant-numeric:tabular-nums; }}

  /* ---- 움직임 ---- */
  /* 1. 요일 카드: 월→금 0.08초 간격으로 살짝 올라오며 등장 */
  .day {{ animation:rise .5s cubic-bezier(.2,.7,.2,1) both; animation-delay:calc(var(--i, 0) * 80ms); }}
  @keyframes rise {{ from {{ opacity:0; transform:translateY(14px); }} to {{ opacity:1; transform:none; }} }}
  /* 4. 가장 많은/적은 날 배지: 카드가 다 올라온 뒤 도장 찍듯 '쾅' */
  .mark {{ display:inline-block; transform:rotate(-4deg);
          animation:stamp .42s cubic-bezier(.3,1.6,.5,1) .9s both; }}
  @keyframes stamp {{ 0% {{ opacity:0; transform:scale(2.4) rotate(-14deg); }}
                     60% {{ opacity:1; transform:scale(.92) rotate(-4deg); }}
                     100% {{ opacity:1; transform:scale(1) rotate(-4deg); }} }}
  .day.is-max, .day.is-min {{ animation:rise .5s cubic-bezier(.2,.7,.2,1) both, thump .28s ease-out 1.05s forwards;
                             animation-delay:calc(var(--i, 0) * 80ms), 1.05s; }}
  @keyframes thump {{ 0% {{ transform:none; }} 35% {{ transform:translateY(2px) scale(.99); }} 100% {{ transform:none; }} }}
  /* 3. 날씨 칩 미니 그림: 칩 크기 안에서만 움직임 */
  .wx {{ width:18px; height:18px; flex:none; color:var(--formula); overflow:hidden; margin-right:-2px; }}
  .wx-sun {{ transform-box:fill-box; transform-origin:center; animation:spin 14s linear infinite; }}
  @keyframes spin {{ to {{ transform:rotate(360deg); }} }}
  .wx-cloud {{ animation:drift 3.2s ease-in-out infinite alternate; }}
  @keyframes drift {{ from {{ transform:translateX(-1.5px); }} to {{ transform:translateX(1.5px); }} }}
  .wx-drop {{ animation:fall 1.05s linear infinite; }}
  @keyframes fall {{ 0% {{ transform:translateY(-1.5px); opacity:0; }} 25% {{ opacity:1; }}
                    100% {{ transform:translateY(4.5px); opacity:0; }} }}
  /* 6. 제목 옆 밥그릇: 김이 모락모락 */
  header.top h1 {{ display:flex; align-items:center; gap:10px; }}
  .bowl {{ width:40px; height:40px; flex:none; color:var(--formula); }}
  .steam path {{ fill:none; stroke:var(--gray); stroke-width:1.8; stroke-linecap:round;
                animation:steam 2.6s ease-in-out infinite; }}
  .steam path:nth-child(2) {{ animation-delay:.85s; }}
  .steam path:nth-child(3) {{ animation-delay:1.7s; }}
  @keyframes steam {{ 0% {{ opacity:0; transform:translateY(3px); }} 30% {{ opacity:.9; }}
                     100% {{ opacity:0; transform:translateY(-5px); }} }}
  @media (prefers-reduced-motion: reduce) {{
    .day, .day.is-max, .day.is-min, .mark, .wx *, .steam path {{ animation:none !important; }}
  }}
</style>
</head>
<body>
<div class="wrap">
<header class="top">
  <h1><svg class="bowl" viewBox="0 0 40 40" aria-hidden="true">
    <g class="steam"><path d="M14 15c-2-3 2-4.5 0-8"/><path d="M20 15c-2-3 2-4.5 0-8"/><path d="M26 15c-2-3 2-4.5 0-8"/></g>
    <path d="M9 20a11 5.5 0 0 1 22 0z" fill="var(--line)"/>
    <path d="M5 20h30a15 13 0 0 1-30 0z" fill="currentColor"/>
    <rect x="14" y="33" width="12" height="3" rx="1.5" fill="currentColor"/>
  </svg>한빛식당 밥 예보</h1>
  <p>(가상) 한빛정밀(주) 본사 구내식당 · 기록 기간 {PERIOD[0]} ~ {PERIOD[1]} · 만든 사람 총무팀 최 대리(가상)</p>
</header>
{NEXT_SECTION}
{SCORE_SECTION}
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
  Chart.defaults.color = C.sub;
  Chart.defaults.borderColor = C.grid;
  Chart.defaults.plugins.tooltip.backgroundColor = C.ink;
  Chart.defaults.plugins.tooltip.titleFont = {{ family: "'Noto Sans KR', sans-serif", size: 14, weight: '700' }};
  Chart.defaults.plugins.tooltip.bodyFont = {{ family: "'Noto Sans KR', sans-serif", size: 14 }};
  Chart.defaults.plugins.tooltip.padding = 10;
  Chart.defaults.plugins.tooltip.cornerRadius = 6;
  const REDUCE = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // 2. 숫자 굴리기: 공식 값 → AI 값 (카드가 올라온 뒤 시작, 끝 값은 HTML에 적힌 AI 값)
  if (!REDUCE) {{
    document.querySelectorAll('.day').forEach(function (card, i) {{
      card.querySelectorAll('.roll').forEach(function (el) {{
        const from = +el.dataset.from, to = +el.dataset.to;
        if (from === to) return;
        el.textContent = from;
        setTimeout(function () {{
          const t0 = performance.now(), dur = 1100;
          (function step(now) {{
            const p = Math.min(1, (now - t0) / dur), e = 1 - Math.pow(1 - p, 3);
            el.textContent = Math.round(from + (to - from) * e);
            if (p < 1) requestAnimationFrame(step); else el.textContent = to;
          }})(t0);
        }}, i * 80 + 450);
      }});
    }});
  }}

  // 5. 그래프는 화면에 보일 때 그리기 시작
  function whenVisible(el, draw) {{
    if (REDUCE || !('IntersectionObserver' in window)) {{ draw(); return; }}
    const io = new IntersectionObserver(function (entries) {{
      if (entries.some(function (e) {{ return e.isIntersecting; }})) {{ io.disconnect(); draw(); }}
    }}, {{ threshold: 0.25 }});
    io.observe(el);
  }}
  const BAR_ANIM = REDUCE ? false : {{ duration: 900, easing: 'easeOutQuart' }};

  const all = D.beliefs.concat([D.payday]);
  all.forEach(function (c, i) {{
    const el = document.getElementById('ch' + i);
    if (!el) return;
    whenVisible(el, function () {{
    const labels = c.groups.map(function (g) {{ return g.label; }});
    const vals = c.groups.map(function (g) {{ return g.value; }});
    // 막대는 무채색: 견주는 대상(첫 묶음 · 돈가스)만 진하게. 판정의 색은 배지가 맡는다.
    const colors = c.groups.map(function (g, j) {{
      if (c.no === 3) return g.label === '돈가스' ? C.formula : C.neutral;
      return j === 0 ? C.formula : C.neutral;
    }});
    new Chart(el, {{
      type: 'bar',
      data: {{ labels: labels, datasets: [{{ data: vals, backgroundColor: colors, borderRadius: 4, barThickness: c.no === 3 ? 14 : 22 }}] }},
      options: {{
        indexAxis: 'y', responsive: true, maintainAspectRatio: false, animation: BAR_ANIM,
        plugins: {{ legend: {{ display: false }},
                   tooltip: {{ callbacks: {{ label: function (t) {{ return '100명당 ' + t.parsed.x.toFixed(1) + '명'; }} }} }} }},
        scales: {{ x: {{ min: 40, border: {{ display: false }}, grid: {{ color: C.grid }} }},
                  y: {{ border: {{ display: false }}, grid: {{ display: false }}, ticks: {{ color: C.ink }} }} }}
      }}
    }});
    }});
  }});

  // 예보 성적표: 시험 기간 선 그래프
  const T = D.test;
  const tl = T.rows.map(function (r) {{ return r.date.slice(5).replace('-', '/') + '(' + r.wd + ')'; }});
  const evIdx = T.rows.map(function (r) {{ return T.events[r.date] ? 1 : 0; }});
  // 사건 날(9/23 · 9/30)은 '주의' 뜻으로 경고색 테두리 점
  const ptR = function (base) {{ return evIdx.map(function (e) {{ return e ? 6 : base; }}); }};
  const ptBorder = function (col) {{ return evIdx.map(function (e) {{ return e ? C.warn : col; }}); }};
  const ptBW = evIdx.map(function (e) {{ return e ? 2.5 : 0; }});

  // 범례 대신 선 끝 라벨: 마지막 점 오른쪽에 이름, 겹치면 위아래로 벌림
  const endLabels = {{
    id: 'endLabels',
    afterDatasetsDraw: function (chart) {{
      if (!chart.$labelsOn) return;  // 선이 다 그려진 뒤에 이름을 붙인다
      const ctx = chart.ctx, area = chart.chartArea, items = [];
      chart.data.datasets.forEach(function (ds, i) {{
        const meta = chart.getDatasetMeta(i);
        const p = meta.data[meta.data.length - 1];
        if (p) items.push({{ y: p.y, x: p.x, text: ds.endLabel, color: ds.borderColor }});
      }});
      items.sort(function (a, b) {{ return a.y - b.y; }});
      const GAP = 17;
      for (let k = 1; k < items.length; k++) {{
        if (items[k].y - items[k - 1].y < GAP) items[k].y = items[k - 1].y + GAP;
      }}
      const over = items.length ? items[items.length - 1].y - area.bottom : 0;
      if (over > 0) items.forEach(function (it) {{ it.y -= over; }});
      ctx.save();
      ctx.font = "700 14px 'Noto Sans KR', sans-serif";
      ctx.textBaseline = 'middle';
      items.forEach(function (it) {{ ctx.fillStyle = it.color; ctx.fillText(it.text, it.x + 8, it.y); }});
      ctx.restore();
    }}
  }};
  // 선 그래프: 왼쪽(9/14)부터 오른쪽(10/15)으로 한 점씩 이어 그리기
  const N = T.rows.length, PER = 1300 / N;
  const prevY = function (ctx) {{
    return ctx.index === 0 ? ctx.chart.scales.y.getPixelForValue(ctx.raw)
      : ctx.chart.getDatasetMeta(ctx.datasetIndex).data[ctx.index - 1].getProps(['y'], true).y;
  }};
  const LINE_ANIM = REDUCE ? false : {{
    x: {{ type: 'number', easing: 'linear', duration: PER, from: NaN,
         delay: function (ctx) {{ if (ctx.type !== 'data' || ctx.xStarted) return 0; ctx.xStarted = true; return ctx.index * PER; }} }},
    y: {{ type: 'number', easing: 'linear', duration: PER, from: prevY,
         delay: function (ctx) {{ if (ctx.type !== 'data' || ctx.yStarted) return 0; ctx.yStarted = true; return ctx.index * PER; }} }},
    onComplete: function (a) {{ if (!a.chart.$labelsOn) {{ a.chart.$labelsOn = true; a.chart.draw(); }} }}
  }};
  const testEl = document.getElementById('ch-test');
  whenVisible(testEl, function () {{
  const lineChart = new Chart(testEl, {{
    type: 'line',
    plugins: [endLabels],
    data: {{ labels: tl, datasets: [
      {{ label: '실제', endLabel: '실제', data: T.rows.map(function (r) {{ return r.actual; }}), borderColor: C.ink, backgroundColor: C.ink,
         borderWidth: 2.5, pointRadius: ptR(0), pointBorderColor: ptBorder(C.ink), pointBorderWidth: ptBW, pointBackgroundColor: '#fff', pointHoverRadius: 5 }},
      {{ label: '우리 예보관(' + T.our + ')', endLabel: 'AI', data: T.rows.map(function (r) {{ return r.ai; }}), borderColor: C.accent, backgroundColor: C.accent,
         borderWidth: 2, pointRadius: 0, pointHoverRadius: 5 }},
      {{ label: '영양사님 공식', endLabel: '공식', data: T.rows.map(function (r) {{ return r.f_prep; }}), borderColor: C.formula, backgroundColor: C.formula,
         borderWidth: 2, borderDash: [6, 4], pointRadius: 0, pointHoverRadius: 5 }}
    ] }},
    options: {{
      responsive: true, maintainAspectRatio: false, animation: LINE_ANIM,
      layout: {{ padding: {{ right: 44, top: 8 }} }},
      interaction: {{ mode: 'index', intersect: false }},
      plugins: {{ legend: {{ display: false }},
                 tooltip: {{ callbacks: {{ afterTitle: function (items) {{ const r = T.rows[items[0].dataIndex]; return T.events[r.date] || ''; }} }} }} }},
      scales: {{ x: {{ border: {{ display: false }}, grid: {{ display: false }}, ticks: {{ maxRotation: 0, autoSkip: true, autoSkipPadding: 12 }} }},
                y: {{ border: {{ display: false }}, grid: {{ color: C.grid }}, ticks: {{ maxTicksLimit: 6 }} }} }}
    }}
  }});
  if (!LINE_ANIM) {{ lineChart.$labelsOn = true; lineChart.draw(); }}
  else setTimeout(function () {{ if (!lineChart.$labelsOn) {{ lineChart.$labelsOn = true; lineChart.draw(); }} }}, 2600);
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
print(f"\n[예보 성적표] 배우는 {TEST['train_days']}일 · 시험 {TEST['test_days']}일 · 최고기온 빈칸 채움 {TEMP_FILL}")
for k, v in mae.items():
    print(f"  {k}: 하루 평균 {v:.2f}인분 차이" + ("  ← 우리 예보관" if k == OUR else ""))
print(f"  영양사님 공식: 하루 평균 {f_mae:.2f}인분 차이")
for r in rows_t:
    print(f"  {r['date']}({r['wd']}) {r['menu']:<5} 실제 {r['actual']} | AI {r['ai_raw']}→{r['ai']} 준비 {r['ai_prep']} "
          f"| 공식 {r['f_raw']}→{r['f_prep']}")
print("  AI:", TEST["ai"])
print("  공식:", TEST["formula"])
print("\n[다음 주 예보] 우리 예보관:", OUR)
for r in next_rows:
    print(f"  {r['date']}({r['wd']}) {r['menu']} {r['weather']} 행사={r['event'] or '없음'} 월급날={r['payday']} "
          f"| 예보 {r['raw']}→{r['fc']}명 준비 {r['prep']} | 공식 {r['f_raw']}→{r['f_prep']} {r['mark']}")
    print(f"     {r['comment']}")
print("구역 순서:", " → ".join(re.findall(r'<section id="([^"]+)"', PAGE)))
print("작성:", OUT.as_posix())
