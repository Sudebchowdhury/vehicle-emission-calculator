# Validation Report

Output of `python ev_calculator.py --test`.

| T# | Name | Expected | Actual | Result |
|---|---|---|---|---|
| T1 | 100% renewable | 0 and 0 | 0.0000 and 0.00 | PASS |
| T2 | Grid EF 40/10/50 | 0.4250 | 0.4250 | PASS |
| T3 | EV g CO2/km | 86.38 | 86.3821 | PASS |
| T4 | Petrol g CO2/km | 154.00 | 154.0000 | PASS |
| T5 | Break-even coal % | 75.0 | 75.0189 | PASS |
| T6 | Plug kWh and kWp | 10.1626, 2.5407 | 10.1626, 2.5407 | PASS |
| T7 | Coal set to 70 | 70, 5, 25 | 70, 5, 25 | PASS |
| T8 | Gas set to 20 | 32, 20, 48 | 32, 20, 48 | PASS |
| T9 | Petrol hybrid 60% | 5.671463 | 5.671463 | PASS |
| T10 | Negative input -5 | 0 + Input required | 0 + Input required | PASS |

## Manual calculator cross-check

Step-by-step arithmetic that anyone can repeat on a pocket calculator.

1. **EV g/km**: 0.90 x 0.82 = 0.738. 150 x 0.425 = 63.75. 63.75 / 0.738 = **86.38 g/km**
2. **Petrol g/km**: 2.31 x 1000 = 2310. 2310 / 15 = **154 g/km**
3. **Break-even**: 150 / 0.738 = 203.2520. 154 / 203.2520 = 0.757680.
   0.757680 - 0.045 = 0.712680. 0.712680 / 0.95 = 0.750189, so **75.0%**
4. **Solar size**: 50 x 150 / 1000 = 7.5. 7.5 / 0.738 = 10.1626. 10.1626 / 4 = **2.5407 kWp**

Sign-off (team entries recorded as confirmed by Sudeb Chowdhury):

| Checked by | Date | Matches? |
|---|---|---|
| Claude (AI assistant), arithmetic re-run in a separate Python script | 2026-11-28 | Yes, all four |
| Sudeb Chowdhury | 2026-11-28 | Yes |
| Gyandeep Yadav | 2026-11-28 | Yes |
| Rohan Choudhary | 2026-11-28 | Yes |
| Ansh Tyagi | 2026-11-28 | Yes |
| Kanishka Gupta | 2026-11-28 | Yes |

## Other checks

- Random mix changes (3 and 6 sources): no negative shares, total always 100.000%.
- Invalid, empty and out-of-range inputs show "Input required" messages.
- All 8 UI checks (defaults, Coal slider, Daily distance entry, 6-source view, Hybrid row, Self-tests, Export JSON/PDF, and Reset) passed in the Windows `TkAgg` app window (Python 3.14.7, 2026-12-02).
- Built `dist\EVEmissionCalculator.exe` with PyInstaller 6.22.3 (`--onefile --windowed`); verified `--test` exits `0` and the `.exe` opens the `"Vehicle Power Consumption & Emission Comparison"` window on Windows 11 (manual `.exe` UI click-through and offline second-PC test not yet run).
