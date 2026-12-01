"""2일차 뉴스 점수 JSONL 검증."""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/checkpoints/d2_news.csv"
SCORES = ROOT / "workbench/day2/outputs/news_scored.jsonl"
EXPECTED_LINES = 100


def expected_label(score: int) -> str:
    if score <= 2:
        return "severe"
    if score <= 4:
        return "high"
    if score == 5:
        return "watch"
    return "low"


def main() -> int:
    with SOURCE.open(encoding="utf-8-sig", newline="") as file:
        source_rows = list(csv.DictReader(file))
    source_by_id = {row["news_id"]: row for row in source_rows}

    lines = SCORES.read_text(encoding="utf-8").splitlines()
    violations: list[str] = []
    if len(lines) != EXPECTED_LINES:
        violations.append(
            f"파일: JSONL 행 수 {len(lines)}개 (기대값 {EXPECTED_LINES}개)"
        )

    for line_number, line in enumerate(lines, start=1):
        if not line.strip():
            violations.append(f"{line_number}행: 빈 줄")
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError as error:
            violations.append(f"{line_number}행: JSON 파싱 오류 ({error.msg})")
            continue
        if not isinstance(record, dict):
            violations.append(f"{line_number}행: JSON 객체가 아님")
            continue

        score = record.get("news_sent_0_10")
        if type(score) is not int or not 0 <= score <= 10:
            violations.append(f"{line_number}행: 점수 {score!r}는 0–10 정수가 아님")
        else:
            label = record.get("label")
            expected = expected_label(score)
            if label != expected:
                violations.append(
                    f"{line_number}행: 점수 {score}의 라벨은 {expected!r}이어야 하나 "
                    f"{label!r}"
                )

        news_id = record.get("news_id")
        source = source_by_id.get(news_id) if isinstance(news_id, str) else None
        if source is None:
            violations.append(
                f"{line_number}행: 원문을 찾을 수 없음 (news_id={news_id!r})"
            )
            continue
        evidence = record.get("evidence")
        if not isinstance(evidence, str) or not evidence:
            violations.append(f"{line_number}행: evidence가 비어 있거나 문자열이 아님")
        elif evidence not in (source["headline"] or "") and evidence not in (
            source["body_short"] or ""
        ):
            violations.append(
                f"{line_number}행: evidence가 원문 headline·body_short에 없음 "
                f"(news_id={news_id})"
            )

    if violations:
        print("검증 위반:")
        for violation in violations:
            print(f"- {violation}")
        return 1

    print(f"검증 통과: {len(lines)}행")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
