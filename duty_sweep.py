import os
import numpy as np
from scipy.integrate import solve_ivp
import matplotlib.pyplot as plt
import pv_model as pv

# --- converter and battery values (assumptions, state them in the README) ---
L, Cin = 120e-6, 470e-6        # inductor (H), input capacitor (F)
Rl = 0.02                      # inductor resistance (ohm)
Vbat, Rbat = 13.0, 0.05        # battery as 13 V source + 0.05 ohm

Rs, Rsh = pv.find_Rs_Rsh()

def make_panel(G, T):
    """Precompute I(V) once, return a fast function Ipv(V)."""
    V = np.linspace(0, pv.p["Voc"] + 1.5, 300)
    I = np.array([pv.pv_current(v, G, T, Rs, Rsh) for v in V])
    keep = I >= 0
    V, I = V[keep], I[keep]
    return lambda v: np.interp(v, V, I, right=0.0)

def rhs(t, x, D, Ipv):
    Vpv, iL = x
    dV = (Ipv(Vpv) - D * iL) / Cin
    diL = (D * Vpv - Vbat - iL * (Rl + Rbat)) / L
    if iL <= 0 and diL < 0:     # diode blocks: current cannot go negative
        diL = 0.0
    return [dV, diL]

def steady_state(D, Ipv, t_end=0.3):
    sol = solve_ivp(rhs, (0, t_end), [18.0, 0.0], args=(D, Ipv),
                    method="Radau", max_step=1e-3)
    return sol.y[0, -1], sol.y[1, -1]

if __name__ == "__main__":
    Ipv = make_panel(1000, pv.T0)
    Ds = np.arange(0.40, 0.951, 0.01)
    P = []
    for D in Ds:
        Vpv, iL = steady_state(D, Ipv)
        P.append(Vpv * float(Ipv(Vpv)))
    P = np.array(P)
    k = int(np.argmax(P))
    print(f"Peak panel power {P[k]:.2f} W at D = {Ds[k]:.2f}")
    print("Expected D near Vbat/Vmp =", round(Vbat / pv.p["Vmp"], 3))

    plt.figure(figsize=(6, 4))
    plt.plot(Ds, P)
    plt.axvline(Vbat / pv.p["Vmp"], ls="--", color="gray", label="Vbat/Vmp")
    plt.xlabel("Duty cycle D"); plt.ylabel("Panel power (W)")
    plt.title("Panel power vs duty cycle (1000 W/m2, 25 C)")
    plt.grid(True); plt.legend(); plt.tight_layout()
    os.makedirs("figures", exist_ok=True)
    plt.savefig("figures/F3_power_vs_duty.png", dpi=150)
