"""Controllers (fixed duty and Perturb and Observe) and the closed-loop simulation.

The converter is the averaged buck model from duty_sweep.py. Every Ts seconds the
controller receives the measured panel power and returns the duty cycle for the
next period.
"""
import numpy as np
from scipy.integrate import solve_ivp
import pv_model as pv

# --- converter and battery values (assumptions, stated in the README) ---
L, Cin = 120e-6, 470e-6        # inductor (H), input capacitor (F)
Rl = 0.02                      # inductor resistance (ohm)
Vbat, Rbat = 13.0, 0.05        # battery as 13 V source + 0.05 ohm

Rs, Rsh = pv.find_Rs_Rsh()     # fitted in pv_model.py (a few seconds)

_tables = {}                   # panel I(V) tables already built, keyed by (G, T in C)

def panel(G, T):
    """Return a fast function Ipv(V) for sunlight G (W/m2) and temperature T (kelvin)."""
    key = (round(G), round(T - 273.15))
    if key not in _tables:
        Tk = key[1] + 273.15
        V = np.linspace(0, pv.p["Voc"] + 1.5, 300)
        I = np.array([pv.pv_current(v, key[0], Tk, Rs, Rsh) for v in V])
        keep = I >= 0
        V, I = V[keep], I[keep]
        _tables[key] = lambda v, V=V, I=I: np.interp(v, V, I, right=0.0)
    return _tables[key]

def rhs(t, x, D, Ipv):
    """The two converter equations: returns the two rates of change."""
    Vpv, iL = x
    dV = (Ipv(Vpv) - D * iL) / Cin
    diL = (D * Vpv - Vbat - iL * (Rl + Rbat)) / L
    if iL <= 0 and diL < 0:     # diode blocks: current cannot go negative
        diL = 0.0
    return [dV, diL]

def fixed_duty(D0=0.72):
    """Controller A: always the same duty cycle."""
    return lambda P: D0

def po_duty(dD, D0=0.72):
    """Controller B: Perturb and Observe on the duty cycle.
    If the power did not rise, reverse the direction of the last D move."""
    mem = {"D": D0, "P_prev": None, "dir": +1}
    def step(P):
        if mem["P_prev"] is not None and P <= mem["P_prev"]:
            mem["dir"] = -mem["dir"]
        mem["D"] = min(max(mem["D"] + mem["dir"] * dD, 0.20), 0.95)
        mem["P_prev"] = P
        return mem["D"]
    return step

def run(controller, G_of_t, T_of_t, t_end, Ts=0.02, D0=0.72):
    """Simulate t_end seconds. Every Ts: run the converter, measure panel power,
    ask the controller for the next D."""
    x = [18.0, 0.0]            # starting panel voltage (V) and inductor current (A)
    D = D0
    out = {"t": [], "D": [], "Vpv": [], "P": [], "G": [], "T": []}
    for k in range(int(round(t_end / Ts))):
        t0 = k * Ts
        G, T = G_of_t(t0), T_of_t(t0)
        Ipv = panel(G, T)
        sol = solve_ivp(rhs, (0, Ts), x, args=(D, Ipv), method="Radau", max_step=1e-3)
        x = [sol.y[0, -1], sol.y[1, -1]]
        P = x[0] * float(Ipv(x[0]))
        out["t"].append(t0 + Ts)
        out["D"].append(D)
        out["Vpv"].append(x[0])
        out["P"].append(P)
        out["G"].append(G)
        out["T"].append(T)
        D = controller(P)
    return {name: np.array(vals) for name, vals in out.items()}
