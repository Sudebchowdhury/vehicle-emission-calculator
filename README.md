# Vehicle Power Consumption & Emission Comparison

SRMU | Team 5 | Project 5 - EV Charging Emission Calculator (Grid Mix -> g CO2/km)

A Python desktop app comparing the CO2 and daily cost of petrol, diesel, electric and hybrid cars.

Course: Fundamentals of Electric and Hybrid Electric Vehicle Technology

## Run (Windows)

Install Python 3.12 from python.org (keep "tcl/tk" ticked), then in this folder:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python ev_calculator.py
```

Self-tests: `.venv\Scripts\python ev_calculator.py --test`. The app runs offline after installation.

## Features

- Sliders and typed values for distance, efficiency, losses, charger and solar yield (press Enter after typing)
- Three sources (Coal, Gas, Renewable) by default; tick "Show 6 sources" for coal, gas, hydro, nuclear, solar, wind
- Linked mix that always totals 100%
- Editable emission factors, mileage, prices and tariff (INR)
- Petrol, diesel, EV and optional petrol or diesel hybrid
- Six live charts, comparison table, break-even coal share and solar kWp
- Reset, Export (JSON + PDF in `reports/`) and 10 self-tests

## Example

Mix 40/10/50 with 150 Wh/km gives 86.38 g CO2/km against 154 g/km for petrol,
break-even at about 75% coal, and 2.54 kWp of solar for 50 km/day.
Figures are operational emissions only; default factors and prices are samples.

## Build the .exe

```powershell
.venv\Scripts\pyinstaller --noconfirm --clean --onefile --windowed --name EVEmissionCalculator ev_calculator.py
```

The result is `dist\EVEmissionCalculator.exe`. Test it on another computer, then upload it to
GitHub Releases. Do not commit it.

## Screenshots

![Three sources](docs/screenshot-dashboard.png)
![Six sources and hybrid](docs/screenshot-charts.png)
![Self-tests](docs/screenshot-tests.png)

## Documents

- [Formulas](docs/formulas.md)
- [Validation report](docs/validation-report.md)

## Team

| Name | Branch |
|---|---|
| Sudeb Chowdhury | EE |
| Gyandeep Yadav | EE |
| Rohan Choudhary | EC |
| Ansh Tyagi | EC |
| Kanishka Gupta | EE |

## License

[MIT](LICENSE)

## Acknowledgements

Project brief: L&T EduTech, EV Mini-Project 5, by Krishna Tumpudi.
Instructor: Krishna Tumpudi Sir
