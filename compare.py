"""Compare fixed duty cycle and Perturb and Observe on scenarios S1 to S4.

Writes results/T1_metrics.csv and figures/F4_S2_tracking.png.
"""
import os
import csv
import numpy as np
import matplotlib.pyplot as plt
import pv_model as pv
from mppt import panel, run, fixed_duty, po_duty

_pm = {}

def pmpp(G, T):
    """True maximum panel power for sunlight G and temperature T (kelvin)."""
    key = (round(G), round(T - 273.15))
    if key not in _pm:
        Ipv = panel(G, T)
        V = np.linspace(0, pv.p["Voc"], 600)
        _pm[key] = max(v * float(Ipv(v)) for v in V)
    return _pm[key]

scenarios = {
    "S1": dict(G=lambda t: 1000, T=lambda t: pv.T0, t_end=3.0, steps=()),
    "S2": dict(G=lambda t: 1000 if t < 2 else (600 if t < 4 else 800),
               T=lambda t: pv.T0, t_end=6.0, steps=(2.0, 4.0)),
    "S3": dict(G=lambda t: 1000, T=lambda t: pv.T0 + 20 * min(t / 4.0, 1.0),
               t_end=4.0, steps=()),
    # stress test: a sudden 20 C jump (not physical, used to show the step-size trade-off)
    "S4": dict(G=lambda t: 1000, T=lambda t: pv.T0 if t < 1.0 else pv.T0 + 20,
               t_end=3.0, steps=(1.0,)),
}

def best_power(r):
    return np.array([pmpp(g, t) for g, t in zip(r["G"], r["T"])])

def efficiency(r):
    """Delivered energy divided by the best possible energy, in percent."""
    return r["P"].sum() / best_power(r).sum() * 100

def energy_mWh(r, Ts=0.02):
    return r["P"].sum() * Ts / 3600 * 1000

def settling_times(r, steps, band=0.02):
    """Time after each step until power stays within +/- band of the new maximum.
    0.0 = never left the band, inf = never settled."""
    Pm = best_power(r)
    out = []
    for i, ts in enumerate(steps):
        end = steps[i + 1] if i + 1 < len(steps) else r["t"][-1] + 1
        seg = (r["t"] > ts) & (r["t"] <= end)
        t = r["t"][seg]
        bad = np.abs(r["P"][seg] - Pm[seg]) > band * Pm[seg]
        if not bad.any():
            out.append(0.0)
        else:
            j = np.where(bad)[0].max()
            out.append(float(t[j + 1] - ts) if j + 1 < len(t) else float("inf"))
    return out

controllers = {"A fixed D=0.72": lambda: fixed_duty(0.72),
               "B P&O dD=0.005": lambda: po_duty(0.005),
               "B P&O dD=0.02": lambda: po_duty(0.02)}

if __name__ == "__main__":
    res = {}
    for s, sc in scenarios.items():
        for n, make in controllers.items():
            res[(s, n)] = run(make(), sc["G"], sc["T"], sc["t_end"])

    rows = []
    for s, sc in scenarios.items():
        base = energy_mWh(res[(s, "A fixed D=0.72")])
        band = 0.01 if s == "S4" else 0.02
        for n in controllers:
            r = res[(s, n)]
            row = dict(scenario=s, controller=n,
                       efficiency_pct=round(efficiency(r), 2),
                       swing_W=round(float(np.ptp(r["P"][-50:])), 2) if s == "S1" else "",
                       settling_s=[round(x, 2) for x in settling_times(r, sc["steps"], band)] if sc["steps"] else "",
                       band=band if sc["steps"] else "",
                       energy_gain_mWh=round(energy_mWh(r) - base, 2))
            rows.append(row)
            print(row)
    os.makedirs("results", exist_ok=True)
    with open("results/T1_metrics.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    # Figure F4: tracking in S2
    sc = scenarios["S2"]
    fig, ax = plt.subplots(figsize=(8, 4))
    r0 = res[("S2", "A fixed D=0.72")]
    ax.plot(r0["t"], best_power(r0), "k--", label="True maximum Pmpp")
    for n in controllers:
        r = res[("S2", n)]
        ax.plot(r["t"], r["P"], label=n)
    ax.set_xlabel("Time (s)"); ax.set_ylabel("Panel power (W)")
    ax.set_title("S2: sunlight steps 1000, 600, 800 W/m2 (25 C)")
    ax.grid(True); ax.legend(); fig.tight_layout()
    os.makedirs("figures", exist_ok=True)
    fig.savefig("figures/F4_S2_tracking.png", dpi=150)
