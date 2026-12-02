"""Vehicle Power Consumption & Emission Comparison - SRMU Team 5, Project 5.

Run:    python ev_calculator.py          (opens the window)
Test:   python ev_calculator.py --test   (prints the 10 self-tests)
"""
import json
import math
import sys
from datetime import datetime
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
from matplotlib.widgets import Button, CheckButtons, Slider, TextBox

THREE = ["coal", "gas", "ren"]
SIX = ["coal", "gas", "hydro", "nuclear", "solar", "wind"]
CLEAN = ["hydro", "nuclear", "solar", "wind"]
NAMES = {"coal": "Coal", "gas": "Gas", "ren": "Renewable", "hydro": "Hydro",
         "nuclear": "Nuclear", "solar": "Solar", "wind": "Wind"}
COLORS = {"coal": "#6B7280", "gas": "#2563EB", "ren": "#16A34A", "hydro": "#0891B2",
          "nuclear": "#A855F7", "solar": "#EAB308", "wind": "#14B8A6",
          "petrol": "#EA580C", "diesel": "#374151", "ev": "#16A34A", "hybrid": "#7C3AED"}
HEAD = "#0B1F3A"

DEFAULTS = {
    "daily_km": 50.0, "wh_km": 150.0, "loss": 18.0, "charger": 90.0, "solar_yield": 4.0,
    "elec": 60.0,
    "coal_ef": 0.95, "gas_ef": 0.45, "ren_ef": 0.0, "hydro_ef": 0.0, "nuclear_ef": 0.0,
    "solar_ef": 0.0, "wind_ef": 0.0,
    "petrol_kmpl": 15.0, "petrol_ef": 2.31, "petrol_price": 105.0,
    "diesel_kmpl": 18.0, "diesel_ef": 2.68, "diesel_price": 92.0, "tariff": 8.0,
}
DEFAULT_MIX = {"coal": 40.0, "gas": 10.0, "ren": 50.0}

# key: (label, unit, minimum, maximum, must_be_positive)
FIELDS = {
    "daily_km": ("Daily distance", "km/day", 0, None, False),
    "wh_km": ("EV efficiency", "Wh/km", 0, None, False),
    "loss": ("Grid T&D loss", "%", 0, 99, False),
    "charger": ("Charger efficiency", "%", 1, 100, False),
    "solar_yield": ("Solar yield", "kWh/kWp/day", 0, None, True),
    "elec": ("Hybrid electric share", "%", 0, 100, False),
    "coal_ef": ("Coal factor", "kg/kWh", 0, None, False),
    "gas_ef": ("Gas factor", "kg/kWh", 0, None, False),
    "ren_ef": ("Renewable factor", "kg/kWh", 0, None, False),
    "hydro_ef": ("Hydro factor", "kg/kWh", 0, None, False),
    "nuclear_ef": ("Nuclear factor", "kg/kWh", 0, None, False),
    "solar_ef": ("Solar factor", "kg/kWh", 0, None, False),
    "wind_ef": ("Wind factor", "kg/kWh", 0, None, False),
    "petrol_kmpl": ("Petrol mileage", "km/L", 0, None, True),
    "petrol_ef": ("Petrol CO2", "kg/L", 0, None, False),
    "petrol_price": ("Petrol price", "INR/L", 0, None, False),
    "diesel_kmpl": ("Diesel mileage", "km/L", 0, None, True),
    "diesel_ef": ("Diesel CO2", "kg/L", 0, None, False),
    "diesel_price": ("Diesel price", "INR/L", 0, None, False),
    "tariff": ("EV tariff", "INR/kWh", 0, None, False),
}
SLIDERS = {"daily_km": (0, 300, 1), "wh_km": (0, 400, 1), "loss": (0, 99, 0.5),
           "charger": (1, 100, 0.5), "solar_yield": (0.1, 8, 0.1), "elec": (0, 100, 1)}


# ---------------------------------------------------------------- calculations
def parse_field(key, text):
    """Return (value or None, error message)."""
    label, _, low, high, positive = FIELDS[key]
    need = f"Input required: {label}"
    try:
        value = float(str(text).strip())
    except ValueError:
        return None, need
    if not math.isfinite(value):
        return None, need
    if value < 0:
        usable = 0.0 if not positive and low <= 0 else None
        return usable, need + " (negative value clamped to 0)"
    if positive and value == 0:
        return None, need + " (must be above 0)"
    if value < low or (high is not None and value > high):
        return None, need + f" ({low} to {high})"
    return value, ""


def redistribute(mix, key, new_value):
    """Set one share and split the rest in proportion; total is always 100.000."""
    total = 100000  # units of 0.001 %
    if not math.isfinite(new_value):
        new_value = 0.0
    chosen = min(total, max(0, round(new_value * 1000)))
    others = [k for k in mix if k != key]
    weights = [max(0.0, mix[k]) for k in others]
    if sum(weights) == 0:
        weights = [1.0] * len(others)
    rest, weight_left = total - chosen, sum(weights)
    out = {key: chosen / 1000}
    for name, weight in zip(others, weights):
        part = round(rest * weight / weight_left) if weight_left > 0 else 0
        out[name] = part / 1000
        rest -= part
        weight_left -= weight
    if rest:  # rounding left-over goes to the largest of the others
        biggest = max(others, key=lambda k: out[k])
        out[biggest] = round(out[biggest] * 1000 + rest) / 1000
    return {k: out[k] for k in mix}


def convert_mix(mix, six):
    """Switch between the three-source and six-source views."""
    if six and "ren" in mix:
        units = round(mix["ren"] * 1000)
        part = units // 4
        out = {"coal": mix["coal"], "gas": mix["gas"]}
        for i, name in enumerate(CLEAN):
            out[name] = (units - 3 * part if i == 3 else part) / 1000
        return out
    if not six and "ren" not in mix:
        ren = sum(round(mix[k] * 1000) for k in CLEAN) / 1000
        return {"coal": mix["coal"], "gas": mix["gas"], "ren": ren}
    return dict(mix)


def safe(func, *args):
    """Run func only on finite numbers; never return NaN or Infinity."""
    if any(a is None or not math.isfinite(a) for a in args):
        return None
    try:
        result = func(*args)
    except (ZeroDivisionError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def grid_factor(mix, p):
    factors = [p.get(f"{k}_ef") for k in mix]
    if any(f is None for f in factors):
        return None
    return safe(lambda *f: sum(s / 100 * x for s, x in zip(mix.values(), f)), *factors)


def ev_g_per_km(wh, ef, charger, loss):
    return safe(lambda w, e, c, l: w * e / (c / 100 * (1 - l / 100)), wh, ef, charger, loss)


def clean_factor(mix, p):
    """Average factor of everything that is not coal or gas."""
    names = [k for k in mix if k not in ("coal", "gas")]
    if any(p.get(f"{k}_ef") is None for k in names):
        return None
    weights = [mix[k] for k in names]
    if sum(weights) == 0:
        weights = [1] * len(names)
    return sum(w * p[f"{k}_ef"] for w, k in zip(weights, names)) / sum(weights)


def break_even(mix, p):
    """Coal share (%) where EV = petrol, gas fixed, coal replacing clean sources."""
    values = [p.get(k) for k in ("wh_km", "charger", "loss", "coal_ef", "gas_ef",
                                 "petrol_kmpl", "petrol_ef")]
    clean = clean_factor(mix, p)
    if any(v is None for v in values) or clean is None:
        return "unavailable", None
    wh, charger, loss, coal_ef, gas_ef, kmpl, petrol_ef = values
    k = wh / (charger / 100 * (1 - loss / 100))
    gas = mix["gas"] / 100
    max_coal = 1 - gas
    petrol_g = petrol_ef * 1000 / kmpl
    at_zero = k * (gas * gas_ef + max_coal * clean)
    slope = k * (coal_ef - clean)
    if slope <= 0:
        if max(at_zero, at_zero + slope * max_coal) <= petrol_g:
            return "never", None
        return ("always", None) if at_zero > petrol_g else ("unavailable", None)
    coal = (petrol_g - at_zero) / slope
    if coal > max_coal:
        return "never", None
    if coal < 0:
        return "always", None
    return "value", coal * 100


def break_even_text(result):
    status, value = result
    return {"never": "Never (EV always cleaner)", "always": "EV already dirtier at 0% coal",
            "unavailable": "-"}.get(status) or f"{value:.1f}%"


def make_vehicle(consumption, cost, co2, gkm):
    return {"consumption": consumption, "cost": cost, "co2_day": co2, "g_km": gkm,
            "co2_month": safe(lambda x: x * 30, co2), "co2_year": safe(lambda x: x * 365, co2),
            "t_year": safe(lambda x: x * 365 / 1000, co2)}


def compute(p, mix, hybrid_type="petrol"):
    mul = lambda a, b: safe(lambda x, y: x * y, a, b)
    div = lambda a, b: safe(lambda x, y: x / y, a, b)
    add = lambda a, b: safe(lambda x, y: x + y, a, b)
    km = p.get("daily_km")

    def fuel(name):
        litres = div(km, p.get(f"{name}_kmpl"))
        return make_vehicle(litres, mul(litres, p.get(f"{name}_price")),
                            mul(litres, p.get(f"{name}_ef")),
                            safe(lambda f, k: f * 1000 / k, p.get(f"{name}_ef"), p.get(f"{name}_kmpl")))

    petrol, diesel = fuel("petrol"), fuel("diesel")
    ef = grid_factor(mix, p)
    battery = safe(lambda d, w: d * w / 1000, km, p.get("wh_km"))
    plug = safe(lambda b, c, l: b / (c / 100) / (1 - l / 100), battery, p.get("charger"), p.get("loss"))
    g_km = ev_g_per_km(p.get("wh_km"), ef, p.get("charger"), p.get("loss"))
    ev = make_vehicle(plug, mul(plug, p.get("tariff")), mul(plug, ef), g_km)
    sources = {}
    for name, share in mix.items():
        kwh = safe(lambda e: e * share / 100, plug)
        sources[name] = {"share": share, "kwh": kwh, "co2": mul(kwh, p.get(f"{name}_ef"))}

    elec = safe(lambda s: s / 100, p.get("elec"))
    fuel_part = safe(lambda s: 1 - s / 100, p.get("elec"))
    kwh = mul(plug, elec)
    litres = div(mul(km, fuel_part), p.get(f"{hybrid_type}_kmpl"))
    hybrid_g = add(mul(elec, g_km), mul(fuel_part, safe(
        lambda f, k: f * 1000 / k, p.get(f"{hybrid_type}_ef"), p.get(f"{hybrid_type}_kmpl"))))
    hybrid = make_vehicle(
        litres, add(mul(kwh, p.get("tariff")), mul(litres, p.get(f"{hybrid_type}_price"))),
        add(mul(kwh, ef), mul(litres, p.get(f"{hybrid_type}_ef"))), hybrid_g)
    hybrid.update(kwh=kwh, type=hybrid_type)

    return {"grid_ef": ef, "battery_kwh": battery, "petrol": petrol, "diesel": diesel, "ev": ev,
            "hybrid": hybrid, "sources": sources, "solar_kwp": div(plug, p.get("solar_yield")),
            "break_even": break_even(mix, p)}


def fmt(value, digits=2):
    return "-" if value is None else f"{value:,.{digits}f}"


def result_sentence(out):
    status, value = out["break_even"]
    middle = {"value": f"Above {value or 0:.1f}% coal the EV loses its advantage.",
              "never": "At no coal share does the EV lose its advantage.",
              "always": "The EV is already dirtier than petrol at 0% coal.",
              "unavailable": "Break-even coal share: -."}[status]
    return (f"On this grid mix the EV emits {fmt(out['ev']['g_km'])} g CO2/km vs "
            f"{fmt(out['petrol']['g_km'])} g/km for petrol.\n{middle} A "
            f"{fmt(out['solar_kwp'])} kWp solar panel makes the daily charge zero-emission.")


# ------------------------------------------------------------------ self-tests
def run_self_tests():
    """Return rows of (id, name, expected, actual, passed)."""
    near = lambda a, b, tol: a is not None and abs(a - b) <= tol
    rows = []
    base = compute(DEFAULTS, DEFAULT_MIX)
    clean = compute(DEFAULTS, {"coal": 0, "gas": 0, "ren": 100})
    rows.append(("T1", "100% renewable", "0 and 0",
                 f"{fmt(clean['grid_ef'], 4)} and {fmt(clean['ev']['g_km'])}",
                 clean["grid_ef"] == 0 and clean["ev"]["g_km"] == 0))
    rows.append(("T2", "Grid EF 40/10/50", "0.4250", fmt(base["grid_ef"], 4),
                 near(base["grid_ef"], 0.425, 1e-9)))
    rows.append(("T3", "EV g CO2/km", "86.38", fmt(base["ev"]["g_km"], 4),
                 near(base["ev"]["g_km"], 86.38, 0.01)))
    rows.append(("T4", "Petrol g CO2/km", "154.00", fmt(base["petrol"]["g_km"], 4),
                 near(base["petrol"]["g_km"], 154, 0.01)))
    rows.append(("T5", "Break-even coal %", "75.0", fmt(base["break_even"][1], 4),
                 near(base["break_even"][1], 75.0, 0.2)))
    rows.append(("T6", "Plug kWh and kWp", "10.1626, 2.5407",
                 f"{fmt(base['ev']['consumption'], 4)}, {fmt(base['solar_kwp'], 4)}",
                 near(base["ev"]["consumption"], 10.1626, 0.001) and near(base["solar_kwp"], 2.5407, 0.001)))
    m = redistribute(DEFAULT_MIX, "coal", 70)
    rows.append(("T7", "Coal set to 70", "70, 5, 25", ", ".join(f"{v:g}" for v in m.values()),
                 list(m.values()) == [70, 5, 25]))
    m = redistribute({"coal": 40, "gas": 0, "ren": 60}, "gas", 20)
    rows.append(("T8", "Gas set to 20", "32, 20, 48", ", ".join(f"{v:g}" for v in m.values()),
                 list(m.values()) == [32, 20, 48]))
    expected = 0.6 * base["ev"]["co2_day"] + 0.4 * base["petrol"]["co2_day"]
    rows.append(("T9", "Petrol hybrid 60%", f"{expected:.6f}", fmt(base["hybrid"]["co2_day"], 6),
                 near(base["hybrid"]["co2_day"], expected, 1e-9)))
    value, error = parse_field("daily_km", "-5")
    rows.append(("T10", "Negative input -5", "0 + Input required", f"{value:g} + {error.split(':')[0]}",
                 value == 0 and error.startswith("Input required")))
    return rows


def tests_text():
    rows = run_self_tests()
    lines = [f"{i:<4} {n:<20} expected {e:<20} actual {a:<22} {'PASS' if ok else 'FAIL'}"
             for i, n, e, a, ok in rows]
    lines.append(f"{sum(r[4] for r in rows)} of {len(rows)} tests passed")
    return "\n".join(lines)


# ------------------------------------------------------------------------- GUI
class App:
    def __init__(self):
        for key in list(plt.rcParams):
            if key.startswith("keymap."):
                plt.rcParams[key] = []  # stop typed letters triggering shortcuts
        plt.rcParams.update({"font.size": 8, "toolbar": "None"})
        self.fig = plt.figure("Vehicle Power Consumption & Emission Comparison",
                              figsize=(16, 9), dpi=90, facecolor="#F8FAFC")
        self.six = self.hybrid_on = self.diesel_hybrid = False
        self.busy = False
        self.timer = None
        self.reset_state()
        self.build()
        self.refresh()

    def reset_state(self):
        self.mix = dict(DEFAULT_MIX)
        self.text = {k: f"{v:g}" for k, v in DEFAULTS.items()}
        self.mix_error = ""

    # ---- widgets
    def label(self, x, y, text, **style):
        return self.fig.text(x, y, text, va="center", **style)

    def add_box(self, x, y, width, initial, on_submit):
        box = TextBox(self.fig.add_axes([x, y - 0.011, width, 0.022]), "", initial=initial)
        box.on_submit(lambda text: None if self.busy else on_submit(text))
        return box

    def add_slider(self, y, low, high, step, value, color, on_change):
        axes = self.fig.add_axes([0.105, y - 0.009, 0.095, 0.018])
        slider = Slider(axes, "", low, high, valinit=value, valstep=step, color=color)
        slider.valtext.set_visible(False)
        slider.on_changed(lambda v: None if self.busy else on_change(v))
        return slider

    def build(self):
        self.fig.text(0.01, 0.975, "Vehicle Power Consumption & Emission Comparison",
                      fontsize=15, fontweight="bold", color=HEAD)
        self.fig.text(0.01, 0.953, "SRMU | Team 5 | Project 5 - EV Charging Emission Calculator "
                      "(Grid Mix -> g CO2/km)", color="#64748B")
        self.sliders, self.boxes, self.mix_sliders, self.mix_boxes = {}, {}, {}, {}
        self.source_labels = {}
        head = dict(fontsize=10, fontweight="bold", color=HEAD)

        self.label(0.01, 0.925, "1. User input", **head)
        y = 0.897
        for key, (low, high, step) in SLIDERS.items():
            label, unit = FIELDS[key][:2]
            if key == "elec":
                continue
            self.label(0.01, y, f"{label} ({unit})")
            self.sliders[key] = self.add_slider(y, low, high, step, DEFAULTS[key], "#2563EB",
                                                lambda v, k=key: self.slide(k, v))
            self.boxes[key] = self.add_box(0.205, y, 0.038, self.text[key],
                                           lambda t, k=key: self.typed(k, t))
            y -= 0.029

        self.label(0.01, 0.745, "2. Electricity mix (%)", **head)
        self.six_check = self.checkbox(0.135, 0.745, 0.11, "Show 6 sources", self.toggle_six)
        for i, name in enumerate(SIX):
            y = 0.715 - i * 0.027
            key = name
            self.source_labels[name] = self.label(0.01, y, NAMES[name])
            self.mix_sliders[key] = self.add_slider(y, 0, 100, 0.1, 0, COLORS[name],
                                                    lambda v, i=i: self.slide_mix(i, v))
            self.mix_boxes[key] = self.add_box(0.205, y, 0.038, "0",
                                               lambda t, i=i: self.typed_mix(i, t))
        self.total_label = self.label(0.01, 0.553, "", fontweight="bold", fontsize=9)

        self.label(0.01, 0.527, "Hybrid", **head)
        self.hybrid_check = self.checkbox(0.055, 0.527, 0.09, "Include Hybrid", self.toggle_hybrid)
        self.diesel_check = self.checkbox(0.15, 0.527, 0.095, "Diesel hybrid", self.toggle_diesel)
        self.label(0.01, 0.499, "Electric share (%)")
        self.sliders["elec"] = self.add_slider(0.499, 0, 100, 1, DEFAULTS["elec"], COLORS["hybrid"],
                                               lambda v: self.slide("elec", v))
        self.boxes["elec"] = self.add_box(0.205, 0.499, 0.038, self.text["elec"],
                                          lambda t: self.typed("elec", t))

        self.label(0.01, 0.468, "3. Assumptions (sample values, editable)", **head)
        self.factor_labels = {}
        for i, name in enumerate(SIX):  # grid factors, left column
            y = 0.440 - i * 0.027
            self.factor_labels[name] = self.label(0.01, y, "")
            self.boxes[f"slot{i}"] = self.add_box(0.083, y, 0.032, "0",
                                                  lambda t, i=i: self.typed_factor(i, t))
        others = ["petrol_kmpl", "petrol_ef", "petrol_price", "diesel_kmpl", "diesel_ef",
                  "diesel_price", "tariff"]
        for i, key in enumerate(others):
            y = 0.440 - i * 0.027
            label, unit = FIELDS[key][:2]
            self.label(0.122, y, f"{label} ({unit})")
            self.boxes[key] = self.add_box(0.212, y, 0.032, self.text[key],
                                           lambda t, k=key: self.typed(k, t))

        self.info = self.fig.text(0.01, 0.245, "", va="top", fontsize=9, linespacing=1.5)
        self.errors = self.fig.text(0.01, 0.165, "", va="top", color="#DC2626", linespacing=1.4)
        self.status = self.fig.text(0.01, 0.062, "Type a value, then press Enter.", color="#64748B")
        self.buttons = []
        for i, (text, action) in enumerate([("Reset", self.reset), ("Export", self.export),
                                            ("Self-tests", self.show_tests)]):
            button = Button(self.fig.add_axes([0.01 + i * 0.08, 0.015, 0.073, 0.032]), text,
                            color="white", hovercolor="#E2E8F0")
            button.on_clicked(lambda _event, f=action: f())
            self.buttons.append(button)

        self.hero = self.fig.text(0.30, 0.965, "", va="top", fontsize=11.5, fontweight="bold",
                                  color=HEAD, linespacing=1.5)
        self.table_axes = self.fig.add_axes([0.28, 0.705, 0.71, 0.18])
        grid = self.fig.add_gridspec(2, 3, left=0.32, right=0.985, bottom=0.065, top=0.655,
                                     hspace=0.38, wspace=0.34)
        self.charts = [self.fig.add_subplot(grid[r, c]) for r in range(2) for c in range(3)]
        self.sync_widgets()

    def checkbox(self, x, y, width, text, action):
        axes = self.fig.add_axes([x, y - 0.013, width, 0.026], frameon=False)
        check = CheckButtons(axes, [text], [False])
        check.on_clicked(lambda _label: None if self.busy else action())
        return check

    # ---- state changes
    def names(self):
        return list(self.mix)

    def slide(self, key, value):
        self.text[key] = f"{value:g}"
        self.sync_widgets(skip_slider=key)
        self.schedule()

    def typed(self, key, text):
        if text.strip() == self.text[key]:
            return
        value, error = parse_field(key, text)
        self.text[key] = text.strip()
        if error and "negative" in error:
            self.status.set_text(error)
            self.text[key] = "0"
        else:
            self.status.set_text("")
        self.sync_widgets()
        self.schedule()

    def slide_mix(self, index, value):
        if index < len(self.mix):
            self.mix = redistribute(self.mix, self.names()[index], float(value))
            self.mix_error = ""
            self.sync_widgets(skip_mix=index)
            self.schedule()

    def typed_mix(self, index, text):
        if index >= len(self.mix):
            return
        name = self.names()[index]
        if text.strip() == f"{self.mix[name]:g}":
            return
        try:
            value = float(text)
            if not math.isfinite(value):
                raise ValueError
        except ValueError:
            self.mix_error = f"Input required: {NAMES[name]} share (mix unchanged)"
        else:
            self.mix_error = (f"Input required: {NAMES[name]} share (negative value clamped to 0)"
                              if value < 0 else "")
            self.mix = redistribute(self.mix, name, value)
        self.sync_widgets()
        self.schedule()

    def factor_name(self, index):
        return self.names()[index] if index < len(self.mix) else None

    def typed_factor(self, index, text):
        name = self.factor_name(index)
        if name:
            self.typed(f"{name}_ef", text)

    def toggle_six(self):
        self.six = self.six_check.get_status()[0]
        self.mix = convert_mix(self.mix, self.six)
        self.sync_widgets()
        self.schedule()

    def toggle_hybrid(self):
        self.hybrid_on = self.hybrid_check.get_status()[0]
        self.schedule()

    def toggle_diesel(self):
        self.diesel_hybrid = self.diesel_check.get_status()[0]
        self.schedule()

    def set_row(self, axes_list, visible):
        for widget in axes_list:
            widget.ax.set_visible(visible)
            widget.set_active(visible)

    def sync_widgets(self, skip_slider=None, skip_mix=None):
        """Make every slider and box show the stored state."""
        self.busy = True
        for key, slider in self.sliders.items():
            value, _ = parse_field(key, self.text[key])
            if key != skip_slider and value is not None:
                slider.set_val(min(slider.valmax, max(slider.valmin, value)))
                # the slider may round or limit; the box keeps the typed number
        for key, box in self.boxes.items():
            if not key.startswith("slot"):
                box.set_val(self.text[key])
        for i, key in enumerate(SIX):
            shown = i < len(self.mix)
            slider, box, slot = self.mix_sliders[key], self.mix_boxes[key], self.boxes[f"slot{i}"]
            self.set_row([slider, box, slot], shown)
            self.source_labels[key].set_visible(shown)
            self.factor_labels[key].set_visible(shown)
            if shown:
                name = self.names()[i]
                self.source_labels[key].set_text(NAMES[name])
                self.factor_labels[key].set_text(f"{NAMES[name]} (kg/kWh)")
                slider.poly.set_facecolor(COLORS[name])
                if i != skip_mix:
                    slider.set_val(self.mix[name])
                box.set_val(f"{self.mix[name]:g}")
                slot.set_val(self.text[f"{name}_ef"])
        for box in list(self.boxes.values()) + list(self.mix_boxes.values()):
            box.cursor.set_visible(False)
        self.busy = False

    def reset(self):
        self.busy = True
        for check in (self.six_check, self.hybrid_check, self.diesel_check):
            if check.get_status()[0]:
                check.set_active(0)
        self.six = self.hybrid_on = self.diesel_hybrid = False
        self.reset_state()
        self.sync_widgets()
        self.status.set_text("Defaults restored.")
        self.refresh()

    def schedule(self):
        """Redraw 60 ms after the last change."""
        if self.timer:
            self.timer.stop()
        self.timer = self.fig.canvas.new_timer(interval=60)
        self.timer.single_shot = True
        self.timer.add_callback(self.refresh)
        self.timer.start()

    # ---- results
    def inputs(self):
        values, errors = {}, []
        hidden = {f"{k}_ef" for k in SIX + THREE if k not in self.mix}
        for key in FIELDS:
            values[key], error = parse_field(key, self.text[key])
            if error and key not in hidden and (key != "elec" or self.hybrid_on):
                errors.append(error)
        if self.mix_error:
            errors.append(self.mix_error)
        return values, errors

    def vehicles(self, out):
        rows = [("petrol", "Petrol", out["petrol"], f"{fmt(out['petrol']['consumption'], 3)} L"),
                ("diesel", "Diesel", out["diesel"], f"{fmt(out['diesel']['consumption'], 3)} L"),
                ("ev", "Pure EV", out["ev"], f"{fmt(out['ev']['consumption'], 3)} kWh")]
        if self.hybrid_on:
            h = out["hybrid"]
            rows.append(("hybrid", f"{h['type'].title()}-Hybrid", h,
                         f"{fmt(h['consumption'])} L + {fmt(h['kwh'])} kWh"))
        return rows

    def refresh(self):
        values, errors = self.inputs()
        out = compute(values, self.mix, "diesel" if self.diesel_hybrid else "petrol")
        self.values, self.out, self.error_list = values, out, errors
        self.hero.set_text(result_sentence(out))
        total = sum(self.mix.values())
        self.total_label.set_text(f"Total: {total:.1f}%")
        self.total_label.set_color("#DC2626" if abs(total - 100) > 0.05 else HEAD)
        plug_wh = safe(lambda w, c, l: w / (c / 100 * (1 - l / 100)),
                       values["wh_km"], values["charger"], values["loss"])
        self.info.set_text(
            f"Grid emission factor: {fmt(out['grid_ef'], 4)} kg CO2/kWh\n"
            f"EV energy: battery {fmt(out['battery_kwh'], 4)} | plug {fmt(out['ev']['consumption'], 4)} kWh/day\n"
            f"Battery {fmt(values['wh_km'], 1)} | plug {fmt(plug_wh, 1)} Wh/km (charger + grid losses)\n"
            f"Break-even coal share: {break_even_text(out['break_even'])}")
        self.errors.set_text("\n".join(errors[:5]))
        self.draw_table(out)
        self.draw_charts(values, out)
        self.fig.canvas.draw_idle()

    def draw_table(self, out):
        axes = self.table_axes
        axes.clear()
        axes.axis("off")
        rows = self.vehicles(out)
        columns = ["Vehicle", "Per day", "Cost (INR/day)", "g CO2/km", "kg CO2/day",
                   "kg/month (x30)", "kg/year (x365)", "t/year"]
        cells = [[name, use, fmt(v["cost"]), fmt(v["g_km"]), fmt(v["co2_day"], 3),
                  fmt(v["co2_month"], 1), fmt(v["co2_year"], 1), fmt(v["t_year"], 3)]
                 for _, name, v, use in rows]
        total = []
        for key in ("cost", "co2_day", "co2_month", "co2_year", "t_year"):
            parts = [v[key] for _, _, v, _ in rows]
            total.append(None if None in parts else sum(parts))
        cells.append(["Total (selected)", "", fmt(total[0]), "", fmt(total[1], 3),
                      fmt(total[2], 1), fmt(total[3], 1), fmt(total[4], 3)])
        table = axes.table(cellText=cells, colLabels=columns, cellLoc="center", bbox=[0, 0, 1, 1],
                           colWidths=[0.15, 0.17, 0.12, 0.1, 0.11, 0.12, 0.12, 0.09])
        table.auto_set_font_size(False)
        table.set_fontsize(8.5)
        co2 = [v["co2_day"] for _, _, v, _ in rows]
        cost = [v["cost"] for _, _, v, _ in rows]
        for i in range(len(rows)):
            green = None not in co2 and abs(co2[i] - min(co2)) < 1e-9
            blue = None not in cost and abs(cost[i] - min(cost)) < 1e-9
            if green and blue:
                table[(i + 1, 0)].get_text().set_text(f"{rows[i][1]} (Best in class)")
            for column in range(len(columns)):
                if green:
                    table[(i + 1, column)].set_facecolor("#DCFCE7")
                if blue and (not green or column == 2):
                    table[(i + 1, column)].set_facecolor("#DBEAFE")
        for column in range(len(columns)):
            table[(0, column)].set_text_props(fontweight="bold", color=HEAD)

    def draw_charts(self, values, out):
        mix_ax, gkm_ax, cost_ax, use_ax, line_ax, source_ax = self.charts
        for axes in self.charts:
            axes.clear()
            axes.set_facecolor("white")
        zero = lambda x: 0 if x is None else x
        rows = self.vehicles(out)
        names = [n.replace("-Hybrid", "\nHybrid") for _, n, _, _ in rows]
        colors = [COLORS[k] for k, _, _, _ in rows]

        used = [k for k in self.mix if self.mix[k] > 0]
        mix_ax.pie([self.mix[k] for k in used], colors=[COLORS[k] for k in used],
                   wedgeprops={"width": 0.4}, startangle=90)
        mix_ax.legend([f"{NAMES[k]} {self.mix[k]:.1f}%" for k in used], loc="center left",
                      bbox_to_anchor=(0.88, 0.5), frameon=False, fontsize=7)
        mix_ax.set_title("Electricity mix")

        gkm_ax.barh(names, [zero(v["g_km"]) for _, _, v, _ in rows], color=colors)
        gkm_ax.invert_yaxis()
        if out["petrol"]["g_km"] is not None:
            gkm_ax.axvline(out["petrol"]["g_km"], color=COLORS["petrol"], linestyle="--")
        gkm_ax.set_title("g CO2/km (dashed = petrol)")

        cost_ax.bar(names, [zero(v["cost"]) for _, _, v, _ in rows], color=colors)
        cost_ax.set_title("Daily operating cost (INR/day)")

        litres = [0 if k == "ev" else zero(v["consumption"]) for k, _, v, _ in rows]
        kwh = [zero(v["consumption"]) if k == "ev" else zero(v.get("kwh")) for k, _, v, _ in rows]
        x = range(len(rows))
        use_ax.bar([i - 0.2 for i in x], litres, 0.4, color=colors, label="Fuel (L/day)")
        use_ax.bar([i + 0.2 for i in x], kwh, 0.4, color="white", edgecolor=colors, hatch="///",
                   label="Electricity (kWh/day)")
        use_ax.set_xticks(list(x), names)
        use_ax.legend(frameon=False, fontsize=7)
        use_ax.set_title("Daily consumption")

        top = 100 - self.mix["gas"]
        clean = clean_factor(self.mix, values)
        coal_points = [top * i / 100 for i in range(101)]
        line = []
        for coal in coal_points:
            ef = safe(lambda a, b, c: coal / 100 * a + self.mix["gas"] / 100 * b + (top - coal) / 100 * c,
                      values["coal_ef"], values["gas_ef"], clean)
            line.append(ev_g_per_km(values["wh_km"], ef, values["charger"], values["loss"]))
        if None not in line:
            line_ax.plot(coal_points, line, color=COLORS["ev"], label="EV")
        if out["petrol"]["g_km"] is not None:
            line_ax.axhline(out["petrol"]["g_km"], color=COLORS["petrol"], linestyle="--", label="Petrol")
        if out["ev"]["g_km"] is not None:
            line_ax.plot(self.mix["coal"], out["ev"]["g_km"], "o", color=HEAD, label="Current")
        status, share = out["break_even"]
        if status == "value":
            line_ax.plot(share, out["petrol"]["g_km"], "D", color=COLORS["petrol"], label="Break-even")
        if line_ax.get_legend_handles_labels()[0]:
            line_ax.legend(frameon=False, fontsize=7)
        line_ax.set_xlabel("Coal share (%), gas fixed")
        line_ax.set_title("Coal share vs EV g CO2/km")

        src = out["sources"]
        source_ax.bar([NAMES[k] for k in src], [zero(s["co2"]) for s in src.values()],
                      color=[COLORS[k] for k in src])
        for i, s in enumerate(src.values()):
            source_ax.annotate(f"{fmt(s['kwh'])}\nkWh", (i, zero(s["co2"])), ha="center",
                               va="bottom", fontsize=6.5)
        source_ax.margins(y=0.3)
        if len(src) > 3:
            source_ax.tick_params(axis="x", labelrotation=40)
        source_ax.set_title("EV: kg CO2/day by source")

    # ---- buttons
    def export(self, folder=None):
        if folder is None:
            base = Path(sys.executable if getattr(sys, "frozen", False) else __file__)
            folder = base.resolve().parent / "reports"
        try:
            folder = Path(folder)
            folder.mkdir(parents=True, exist_ok=True)
            stem = folder / f"EV_Emission_Report_{datetime.now():%Y-%m-%d_%H%M}"
            report = {"timestamp": datetime.now().isoformat(), "currency": "INR",
                      "inputs": self.values, "mix_percent": self.mix, "outputs": self.out,
                      "hybrid_included": self.hybrid_on, "validation_messages": self.error_list}
            stem.with_suffix(".json").write_text(json.dumps(report, indent=2), encoding="utf-8")
            self.fig.savefig(stem.with_suffix(".pdf"), facecolor=self.fig.get_facecolor())
            self.status.set_text("Saved JSON and PDF in the reports folder.")
        except OSError as error:
            self.status.set_text(f"Export failed: {error.strerror}")
        self.fig.canvas.draw_idle()

    def show_tests(self):
        self.test_figure = plt.figure("Self-tests", figsize=(9, 3.6), dpi=90)
        self.test_figure.text(0.02, 0.95, tests_text(), va="top", family="monospace", fontsize=8.5,
                              linespacing=1.6)
        self.test_figure.show()


def main():
    if "--test" in sys.argv:
        print(tests_text())
        sys.exit(0 if all(r[4] for r in run_self_tests()) else 1)
    if matplotlib.get_backend().lower() == "agg":
        sys.exit("No window system found. Install Python with Tcl/Tk support.")
    app = App()
    manager = app.fig.canvas.manager
    window = getattr(manager, "window", None)
    if window is not None and hasattr(window, "state"):
        try:
            window.state("zoomed")  # maximise on Windows
        except Exception:
            pass
    plt.show()


if __name__ == "__main__":
    main()
