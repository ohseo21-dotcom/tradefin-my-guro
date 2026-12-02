"""design.md 토큰의 글자-바탕 대비(WCAG 2.x)를 계산한다.

실행: uv run python scripts/contrast_check.py
"""


def _lin(c: float) -> float:
    c = c / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)


def contrast(fg: str, bg: str) -> float:
    a, b = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


# design.md 토큰(값을 바꾸면 여기도 같이 바꾼다)
T = {
    "bg": "#F6F6F4",
    "surface": "#FFFFFF",
    "border": "#DEDED9",
    "text": "#1B1D21",
    "text-muted": "#5C6069",
    "accent": "#1F5C99",
    "grade-s": "#2E7D4F",
    "grade-a": "#B7C94A",
    "grade-b": "#F2B33D",
    "grade-c": "#C0392B",
    "on-grade-s": "#FFFFFF",
    "on-grade-a": "#1B1D21",
    "on-grade-b": "#1B1D21",
    "on-grade-c": "#FFFFFF",
    "on-accent": "#FFFFFF",
}

PAIRS = [
    ("본문 글자", "text", "bg"),
    ("본문 글자", "text", "surface"),
    ("보조 글자", "text-muted", "bg"),
    ("보조 글자", "text-muted", "surface"),
    ("강조 글자(슬라이더 값 · 링크)", "accent", "surface"),
    ("강조 바탕 위 글자", "on-accent", "accent"),
    ("등급 S 라벨", "on-grade-s", "grade-s"),
    ("등급 A 라벨", "on-grade-a", "grade-a"),
    ("등급 B 라벨", "on-grade-b", "grade-b"),
    ("등급 C 라벨", "on-grade-c", "grade-c"),
]

if __name__ == "__main__":
    print("| 쓰는 곳 | 글자 | 바탕 | 대비 | 4.5 이상 |")
    print("|---|---|---|---:|---|")
    worst = None
    for name, fg, bg in PAIRS:
        r = contrast(T[fg], T[bg])
        worst = r if worst is None else min(worst, r)
        print(f"| {name} | `{fg}` {T[fg]} | `{bg}` {T[bg]} | {r:.2f} : 1 | {'예' if r >= 4.5 else '아니오'} |")
    print(f"\n가장 낮은 값: {worst:.2f} : 1")
