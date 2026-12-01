# Halden Industrial Supplies Ltd. — 대금 지급 위험 신호 점검 (1일차 A-2 · A1)

> 가상 기업 교육용 분석입니다. 원천: `data/day1/reports/halden_fictional_annual_report.md` (FY2026, 2025-07-01 ~ 2026-06-30)
> 관점: 수출기업 신용관리 분석가 · 전제: 60일 O/A(사후송금) 수출 · **최종 결정은 사람이 합니다.**
> 파생 수치는 `scripts/d1_halden_ratios.py`로 계산했습니다(`uv run python scripts/d1_halden_ratios.py`).

## 1. 체크리스트 8개 유형 점검 결과

| # | 유형 | 결과 | 심각도 |
|---|---|---|:---:|
| 1 | 계속기업 불확실성 | 감사보고서·주석 2에 중요한 불확실성 명시 | 상 |
| 2 | 유동성 부족 | 현금 감소, 최소 여유자금 £0.9m 전망, 공급망금융 한도 축소 | 상 |
| 3 | 차입 약정 위반 | 2026-03-31 레버리지 약정 미달 → 조건부 면제 | 상 |
| 4 | 차입 만기 | RCF 2027-03-31 만기, 갱신 조건 미합의 → 유동부채 분류 | 상 |
| 5 | 매출 감소·영업손실 | 매출 −7.0%, 영업손실 £0.9m | 중 |
| 6 | 자본잠식 | **명시되지 않음** (순자산 £21.1m, 자본금 £2.0m 대비 10.6배. 다만 순손실로 순자산 £1.77m 감소) | – |
| 7 | 결제조건 변경 | 공급사 60→90일 연장, L/C→O/A 전환, 최대 고객 90일 | 상 |
| 8 | 구조조정 | **명시되지 않음** ("decisive action on costs" 언급만 있고, 인력 감축·사업 매각 등 구체 내용 없음) | – |

## 2. 위험 신호 표

| 신호 | 원문 인용 | 위치 | 심각도 |
|---|---|---|:---:|
| 계속기업 중요한 불확실성(감사인) | "these events or conditions, along with the other matters set out in note 2, indicate that a material uncertainty exists that may cast significant doubt on the Company's ability to continue as a going concern." | [H5] p.14 | 상 |
| 하방 시나리오에서 약정 재위반 | "In a reasonably possible downside scenario, in which revenue is 5% below the base case, the Company would not meet the minimum EBITDA covenant at 31 December 2026 and would require a further waiver from the bank." | [H8] 주석 2, p.21 | 상 |
| 계속기업 전망이 **공급사 결제조건 유지**를 전제 | "that current supplier payment terms are maintained" | [H8] 주석 2, p.21 | 상 |
| 유동성 여유 극히 작음 | "In the base case the Company operates within its facilities, with minimum headroom of £0.9 million in November 2026." | [H8] 주석 2, p.21 | 상 |
| 차입 약정 위반 | "At the 31 March 2026 quarterly test date the Company did not meet its leverage covenant." | [H3] p.5 | 상 |
| 면제 조건: 한도 축소·금리 인상 | "(i) the facility limit was reduced from £15.0 million to £11.0 million; (ii) the margin increased from 2.25% to 3.75% over SONIA" | [H8] 주석 15, p.30 | 상 |
| 차입 만기 임박·갱신 미합의 | "The facility expires on 31 March 2027. Discussions on a renewal have commenced, but no terms had been agreed at the date of approval of these financial statements." | [H8] 주석 15, p.30 | 상 |
| 은행 담보가 전 자산에 설정(무담보 채권자 후순위) | "is secured by a fixed and floating charge over all of the Company's assets." | [H8] 주석 15, p.30 | 중 |
| 공급망금융 한도 £10.0m → £3.0m | "the bank reduced the programme limit from £10.0 million to £3.0 million with effect from 1 August 2026." | [H8] 주석 16, p.31 | 상 |
| 공급사 장기 결제는 조기지급 가능 전제 | "Certain suppliers agreed to extended payment terms on the basis that early payment would be available under the programme." | [H8] 주석 16, p.31 | 상 |
| 공급사 결제조건 연장·L/C → O/A 전환 | "extending standard payment terms from 60 to 90 days from the bill of lading date and replacing documentary letters of credit with open account terms for suppliers representing approximately 35% of our purchases." | [H3] p.5 | 상 |
| 매입채무 회전일수 급증 | "Creditor days increased to 88 (2025: 62)." | [H3] p.5 | 상 |
| 영업현금흐름이 운전자본 조정에 의존 | "Net cash generated from operating activities was £1.9 million (2025: £4.6 million), of which working capital initiatives contributed £4.4 million." | [H3] p.5 | 중 |
| 매출 감소·마진 하락·영업손실 | "Revenue was £86.4 million (2025: £93.0 million), a decrease of 7.0%" / "we reported an operating loss of £0.9 million (2025: operating profit of £3.5 million)." | [H1] p.3 | 중 |
| 고객 집중도 상승 | "Our largest customer accounted for 31% of revenue (2025: 24%) and our three largest customers for 52% (2025: 44%)." | [H4] p.7 | 중 |
| 매출채권 장기화·연체 증가 | "Trade receivables more than 60 days past due were £2.6 million (2025: £0.9 million)." | [H8] 주석 13, p.28 | 중 |
| 최대 고객 결제조건 90일로 연장 | "mainly reflecting the move of our largest customer to 90-day payment terms from January 2026" | [H3] p.5 | 중 |

### 보조 수치 (계산식 · `scripts/d1_halden_ratios.py`)

| 지표 | 계산식 | FY2026 | FY2025 |
|---|---|---:|---:|
| 유동비율 | 40,500 ÷ 28,920 | 1.40배 | 2.37배 |
| 당좌비율 | (40,500 − 19,450) ÷ 28,920 | 0.73배 | 1.16배 |
| 현금비율 | 1,140 ÷ 28,920 | 3.9% | 17.4% |
| 순차입금/EBITDA | 7.2 ÷ 1.1 (약정 한도 3.0배) | 6.5배 | 1.1배 |
| 최소 EBITDA 약정 대비 부족 | 2.5 − 1.1 (£m, FY2026 실적 기준 참고치 · 약정 기간은 2026-12-31까지 12개월이라 정확한 값은 확인 필요) | 1.4 | – |
| RCF 잔여 한도 | 11.0 − 8.4 (£m) | 2.6 | – |
| 공급망금융 한도 초과분 | 7.6 − 3.0 (£m) | 4.6 | – |
| 증자 반영 후 잔여 부족 | 4.6 − 4.0 (£m) | 0.6 | – |

## 3. 안심 요소 표

| 안심 요소 | 원문 인용 | 위치 | 한계 |
|---|---|---|---|
| 모회사 £4.0m 현금 증자 | "Altmoor Holdings Ltd, the Company's parent company, subscribed £4.0 million in cash for 4,000,000 new ordinary shares of £1 each." | [H8] 주석 24, p.34 | 공급망금융 축소분 £4.6m에 못 미치며, 증자를 반영하고도 중요한 불확실성 판단은 유지 |
| 감사의견 적정 | "Our opinion is not modified in respect of this matter." | [H5] p.14 | 계속기업 강조사항은 그대로 남음 |
| 은행이 약정 위반 면제 | "On 12 May 2026 the bank agreed to waive the covenant breach for the March and June 2026 test dates" | [H3] p.5 | 한도 축소·금리 인상 조건부, 2026-12 재시험 |
| 매출채권 대부분 신용보험 부보 | "91% of gross trade receivables (2025: 89%) were covered by trade credit insurance with Arcbridge Credit Insurance Ltd." | [H8] 주석 13, p.28 | 바이어의 매출채권 보험이며, **우리(수출자)의 대금은 보호하지 않음** |
| 대손 손실 낮은 수준 | "impairment losses recognised on trade receivables were £0.1 million (2025: £0.1 million)." | [H8] 주석 13, p.28 | 연체 £2.6m 증가 추세와 함께 봐야 함 |
| 순자산 양(+) 유지 | "Net assets 21,110" | [H7] p.19 | 영업권·무형 £3.96m 포함, 손실 지속 시 감소 |
| 기본 시나리오는 한도 내 운영 | "In the base case the Company operates within its facilities" | [H8] 주석 2, p.21 | 여유 £0.9m, 매출 −5%면 약정 미달 |

## 4. 세 줄 요약

1. **계속기업 불확실성 · 약정 위반 · 2027-03 차입 만기**가 겹쳐 있으며, 은행은 한도를 £15.0m→£11.0m, 공급망금융을 £10.0m→£3.0m로 줄여 이미 위험 노출을 낮추고 있습니다.
2. 이 회사는 **공급사 결제 연장(60→90일, L/C→O/A)으로 현금을 버티는 구조**이고, 계속기업 전망 자체가 "공급사 결제조건 유지"를 전제로 하므로 우리 같은 공급사가 사실상 신용을 공여하는 위치입니다.
3. 모회사 증자 £4.0m·적정의견·은행 면제는 단기 완충이지만 공급망금융 축소분(£4.6m)을 다 메우지 못하며, 60일 O/A 지속 여부는 **수출보험 인수 가능성·한도 축소·결제조건 단축/보증 요구** 등을 놓고 담당자가 판단해야 합니다.

> 확인 필요: 2026-07 이후 분기 실적, RCF 갱신 협상 결과, 우리 회사에 대한 실제 지급 이력(연체 여부), K-SURE 등 수출보험 인수 한도.
