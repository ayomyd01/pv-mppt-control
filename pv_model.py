import os
import numpy as np
from scipy.optimize import fsolve
import matplotlib.pyplot as plt

# --- panel values ---
p = {"Pmax": 100, "Vmp": 18, "Imp": 5.56,
     "Voc": 21.6, "Isc": 5.97, "Ns": 36,
     "Ki": 0.05, "Kv": -0.29}

T0 = 25 + 273.15                       # 25 C in kelvin
k_q = 8.617e-5                         # k/q, volts per kelvin
Ki_amps = p["Isc"] * p["Ki"] / 100     # amps per degree C
Kv_volts = p["Voc"] * p["Kv"] / 100    # volts per degree C
a = 1.3                                # diode ideality factor (assumed)

def Iph(G, T):
    return (p["Isc"] + Ki_amps * (T - 298.15)) * G / 1000

def I0(T):
    Vt_T = p["Ns"] * k_q * T
    num = p["Isc"] + Ki_amps * (T - 298.15)
    Voc_T = p["Voc"] + Kv_volts * (T - 298.15)
    den = np.exp(Voc_T / (a * Vt_T)) - 1
    return num / den

def pv_current(V, G, T, Rs, Rsh):
    Vt_T = p["Ns"] * k_q * T
    ip = Iph(G, T)
    i0 = I0(T)
    def f(I):
        Vd = V + I * Rs
        return ip - i0 * (np.exp(Vd / (a * Vt_T)) - 1) - Vd / Rsh - I
    return fsolve(f, ip)[0]

def Rsh_from_Rs(Rs):
    Vt_T = p["Ns"] * k_q * T0
    Vd = p["Vmp"] + p["Imp"] * Rs
    leak = I0(T0) * (np.exp(Vd / (a * Vt_T)) - 1)
    return Vd / (Iph(1000, T0) - leak - p["Imp"])

def max_power(Rs, Rsh, G=1000, T=T0):
    V = np.linspace(0, p["Voc"], 150)
    P = [v * pv_current(v, G, T, Rs, Rsh) for v in V]
    k = int(np.argmax(P))
    return P[k], V[k]

def find_Rs_Rsh():
    Pe = p["Vmp"] * p["Imp"]
    Rs = 0.0
    while True:
        Rsh = Rsh_from_Rs(Rs)
        Pm, Vm = max_power(Rs, Rsh)
        if Pm <= Pe:
            return Rs, Rsh
        Rs += 0.001

def curve(G, T, Rs, Rsh):
    V = np.linspace(0, p["Voc"] + 1.5, 200)
    I = np.array([pv_current(v, G, T, Rs, Rsh) for v in V])
    keep = I >= 0
    return V[keep], I[keep], (V * I)[keep]

def plot_family(cases, labels, title, filename, Rs, Rsh):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    for (G, T), lab in zip(cases, labels):
        V, I, P = curve(G, T, Rs, Rsh)
        ax1.plot(V, I, label=lab)
        ax2.plot(V, P, label=lab)
    ax1.set_xlabel("Voltage (V)"); ax1.set_ylabel("Current (A)"); ax1.set_title("I-V curve")
    ax2.set_xlabel("Voltage (V)"); ax2.set_ylabel("Power (W)"); ax2.set_title("P-V curve")
    ax1.legend(); ax1.grid(True); ax2.grid(True)
    fig.suptitle(title)
    fig.tight_layout()
    os.makedirs("figures", exist_ok=True)
    fig.savefig(filename, dpi=150)

if __name__ == "__main__":
    # --- run ---
    Rs, Rsh = find_Rs_Rsh()
    print("Rs =", Rs, "ohm")
    print("Rsh =", Rsh, "ohm")
    print("Pmax, Vmp of model:", max_power(Rs, Rsh))
    print("Isc at 1000:", pv_current(0, 1000, T0, Rs, Rsh))

    plot_family([(1000, T0), (800, T0), (600, T0)],
                ["G = 1000 W/m2", "G = 800 W/m2", "G = 600 W/m2"],
                "Effect of irradiance (25 C)", "figures/F1_irradiance.png", Rs, Rsh)

    plot_family([(1000, 298.15), (1000, 308.15), (1000, 318.15)],
                ["T = 25 C", "T = 35 C", "T = 45 C"],
                "Effect of temperature (1000 W/m2)", "figures/F2_temperature.png", Rs, Rsh)

