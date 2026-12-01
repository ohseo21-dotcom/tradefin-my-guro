"""1일차 A-2: Halden(가상) 연차보고서 위험 신호 점검용 보조 수치.

원천: data/day1/reports/halden_fictional_annual_report.md
[H2] KPI(£m), [H7] 재무상태표(£'000), [H8] 주석 15·16·24(£m)
"""

# [H7] 재무상태표 (£'000)
bs = {
    2026: dict(cur_assets=40_500, inventories=19_450, cash=1_140, cur_liab=28_920,
               bank_cur=8_370, equity=21_110, share_capital=2_000, trade_payables=16_580),
    2025: dict(cur_assets=39_000, inventories=19_860, cash=2_860, cur_liab=16_450,
               bank_cur=0, equity=22_880, share_capital=2_000, trade_payables=12_160),
}

print("| 지표 | 계산식 | FY2026 | FY2025 |")
print("|---|---|---:|---:|")
cr = {y: v["cur_assets"] / v["cur_liab"] for y, v in bs.items()}
print(f"| 유동비율 | 유동자산 ÷ 유동부채 | {cr[2026]:.2f}배 | {cr[2025]:.2f}배 |")
qr = {y: (v["cur_assets"] - v["inventories"]) / v["cur_liab"] for y, v in bs.items()}
print(f"| 당좌비율 | (유동자산 − 재고) ÷ 유동부채 | {qr[2026]:.2f}배 | {qr[2025]:.2f}배 |")
cb = {y: v["cash"] / v["cur_liab"] for y, v in bs.items()}
print(f"| 현금비율 | 현금 ÷ 유동부채 | {cb[2026]:.1%} | {cb[2025]:.1%} |")
eq = {y: v["equity"] / v["share_capital"] for y, v in bs.items()}
print(f"| 자본/자본금 | 총자본 ÷ 자본금 | {eq[2026]:.1f}배 | {eq[2025]:.1f}배 |")

# [H2] KPI (£m) / 주석 15
net_debt, ebitda = 7.2, 1.1
print(f"| 순차입금/EBITDA | 7.2 ÷ 1.1 (약정 한도 3.0배) | {net_debt / ebitda:.1f}배 | {6.1 / 5.5:.1f}배 |")
print(f"| EBITDA 약정 부족분 | 2.5 − 1.1 (£m, FY2026 실적 기준 참고치) | {2.5 - ebitda:.1f} | - |")
print(f"| RCF 잔여 한도 | 11.0 − 8.4 (£m) | {11.0 - 8.4:.1f} | - |")

# 주석 16 / 24 (£m)
sf_used, sf_new_limit, equity_in = 7.6, 3.0, 4.0
gap = sf_used - sf_new_limit
print(f"| 공급망금융 초과분 | 이용액 7.6 − 새 한도 3.0 (£m) | {gap:.1f} | - |")
print(f"| 증자 후 잔여 부족 | 4.6 − 증자 4.0 (£m) | {gap - equity_in:.1f} | - |")
