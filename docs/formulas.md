# Formulas

## Symbols

| Symbol | Meaning | Unit |
|---|---|---|
| `share_frac`, `gas_frac` | Source share of the grid mix | 0 to 1 |
| `source_factor`, `coal_ef`, `gas_ef` | Emission factor of a source | kg CO2/kWh |
| `grid_EF` | Grid emission factor | kg CO2/kWh |
| `daily_km` | Distance per day | km/day |
| `Wh_per_km` | EV consumption at the battery | Wh/km |
| `charger_frac` | Charger efficiency | 0 to 1 |
| `loss_frac` | Grid T&D loss | 0 to 1 |
| `petrol_kmpl`, `diesel_kmpl` | Mileage | km/L |
| `petrol_factor`, `diesel_factor` | Fuel emission factor | kg CO2/L |
| `petrol_price`, `diesel_price` | Fuel price | INR/L |
| `tariff` | Electricity price | INR/kWh |
| `solar_kwh_per_kwp_day` | Solar yield | kWh per kWp per day |

Worked examples use the defaults: 50 km/day, 150 Wh/km, charger 90%, T&D loss 18%,
mix 40/10/50, factors 0.95/0.45/0.00, petrol 15 km/L, 2.31, 105 INR/L, diesel 18 km/L,
2.68, 92 INR/L, tariff 8 INR/kWh, solar 4 kWh/kWp/day.

## Core formulas

| Formula | Unit | Worked example |
|---|---|---|
| `grid_EF = sum(share_frac * source_factor)` | kg CO2/kWh | 0.40*0.95 + 0.10*0.45 + 0.50*0.00 = **0.4250** |
| `EV_g_per_km = Wh_per_km * grid_EF / (charger_frac * (1 - loss_frac))` | g CO2/km | 150*0.425 / (0.90*0.82) = **86.38** |
| `EV_kg_per_day = daily_km * EV_g_per_km / 1000` | kg/day | 50*86.3821/1000 = **4.3191** |
| `EV_kWh_battery_day = daily_km * Wh_per_km / 1000` | kWh/day | 50*150/1000 = **7.5000** |
| `EV_kWh_plug_day = daily_km * Wh_per_km / 1000 / charger_frac / (1 - loss_frac)` | kWh/day | 7.5/0.90/0.82 = **10.1626** |
| `EV_CO2_kg_day = EV_kWh_plug_day * grid_EF` | kg/day | 10.1626*0.425 = **4.3191** |
| `EV_cost_day = EV_kWh_plug_day * tariff` | INR/day | 10.1626*8 = **81.30** |
| `Petrol_L_per_day = daily_km / petrol_kmpl` | L/day | 50/15 = **3.3333** |
| `Petrol_CO2_kg_day = Petrol_L_per_day * petrol_factor` | kg/day | 3.3333*2.31 = **7.7000** |
| `Petrol_cost_day = Petrol_L_per_day * petrol_price` | INR/day | 3.3333*105 = **350.00** |
| `Petrol_g_per_km = petrol_factor * 1000 / petrol_kmpl` | g CO2/km | 2.31*1000/15 = **154.00** |
| `Diesel_L_per_day = daily_km / diesel_kmpl` | L/day | 50/18 = **2.7778** |
| `Diesel_CO2_kg_day = Diesel_L_per_day * diesel_factor` | kg/day | 2.7778*2.68 = **7.4444** |
| `Diesel_cost_day = Diesel_L_per_day * diesel_price` | INR/day | 2.7778*92 = **255.56** |
| `Diesel_g_per_km = diesel_factor * 1000 / diesel_kmpl` | g CO2/km | 2.68*1000/18 = **148.89** |
| `Solar_kWp = EV_kWh_plug_day / solar_kwh_per_kwp_day` | kWp | 10.1626/4 = **2.5407** |
| `Monthly_kg = daily_kg * 30` | kg | EV: 4.3191*30 = **129.57** |
| `Annual_kg = daily_kg * 365` | kg | EV: 4.3191*365 = **1576.47** |
| `Annual_t = Annual_kg / 1000` | t | 1576.47/1000 = **1.576** |

## Break-even coal share

Gas is fixed and coal replaces renewable only.

```
K             = Wh_per_km / (charger_frac * (1 - loss_frac))
max_coal_frac = 1 - gas_frac
petrol_g      = petrol_factor * 1000 / petrol_kmpl
c             = (petrol_g / K - gas_frac * gas_ef) / coal_ef      (ren_ef = 0)
```

- `c > max_coal_frac`: "Never (EV always cleaner)"
- `c < 0`: "EV already dirtier at 0% coal"
- otherwise: break-even = `c * 100` %

Example: K = 150/0.738 = 203.252; c = (154/203.252 - 0.10*0.45)/0.95
= (0.75768 - 0.045)/0.95 = 0.75019, so **75.0%**.

If the renewable factor is edited above zero, the app uses the general form
`c = (petrol_g/K - gas_frac*gas_ef - (1 - gas_frac)*ren_ef) / (coal_ef - ren_ef)`,
which reduces to the formula above when `ren_ef = 0`.

## Hybrid (60% electric, petrol)

| Formula | Worked example |
|---|---|
| `EV_distance = daily_km * elec%/100` | 50*0.60 = **30 km** |
| `Fuel_distance = daily_km * fuel%/100` | 50*0.40 = **20 km** |
| `kWh_plug = EV_distance * Wh_per_km / 1000 / charger_frac / (1 - loss_frac)` | 30*150/1000/0.9/0.82 = **6.0976 kWh** |
| `Fuel_L = Fuel_distance / mileage` | 20/15 = **1.3333 L** |
| `Cost = kWh_plug * tariff + Fuel_L * fuel_price` | 6.0976*8 + 1.3333*105 = **188.78 INR/day** |
| `CO2 = kWh_plug * grid_EF + Fuel_L * fuel_factor` | 6.0976*0.425 + 1.3333*2.31 = **5.6715 kg/day** |
| `Combined_g_per_km = CO2 / daily_km * 1000` | 5.6715/50*1000 = **113.43** |

The hybrid model uses the same mileage as the conventional car. Real hybrids usually
achieve better fuel mileage, so edit the mileage if you have a measured value.

## Six-source view

Ticking "Show 6 sources" splits Renewable equally into hydro, nuclear, solar and wind; unticking adds them back.
`grid_EF` sums all six. For break-even, coal replaces the four clean sources in their current proportions, and
`ren_ef` is their share-weighted average factor.

## Mix redistribution

For a changed share `v` (clamped to 0 to 100): `rest = 100 - v`. Each other source receives
its proportional part of `rest`. With three sources the other two receive
`rest * a/(a+b)` and the remainder, where `a` and `b` are their current shares. If
`a + b = 0`, each gets `rest/2`. Arithmetic is done in whole units of 0.001%.

Example: (40, 10, 50), set coal = 70: rest = 30, gas = 30*10/60 = **5**, renewable = **25**.
