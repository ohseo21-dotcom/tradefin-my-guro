# 뉴스 점수 평가

정답 CSV의 20건을 `news_id`로 채점 결과와 대조했습니다.

| 지표 | 계산 | 결과 |
|---|---|---:|
| MAE | Σ\|예측 점수 − 정답 점수\| / 20 = 7 / 20 | 0.35점 |
| ±2점 이내 비율 | 절대 오차가 2 이하인 건수 / 20 = 20 / 20 | 100% |
| 라벨 일치율 | 라벨 일치 건수 / 20 = 18 / 20 | 90% |

최대 절대 오차는 1점이며 7건이 동률입니다. 아래에는 그중 라벨도 불일치한 2건을 기록했습니다.

1. **N01374 — 예측 3점(high), 정답 2점(severe), 오차 1점.** 원문: “Corida Trading LLC lays off half of staff as orders collapse” / “Remaining employees have not been paid for 6 weeks.” 장기 임금 체불과 대규모 감원을 정답의 severe 기준보다 낮은 위험도로 평가했습니다.
2. **N01339 — 예측 4점(high), 정답 5점(watch), 오차 1점.** 원문: “Nilora Water & Wastewater Authority warns margins will narrow on higher input costs” / “Management expects operating margin to fall by about 19 points this year.” 큰 폭의 마진 하락에 가중치를 두어, 정답의 약한 부정·경계 기준보다 한 단계 낮게 점수화했습니다.
