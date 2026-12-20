# MPPT control of a PV panel with a buck converter (simulation)

A simulation-only project. A single-diode PV model feeds an averaged buck converter that charges
a 12 V battery. Fixed duty cycle is compared with Perturb and Observe (P&O) under steady
conditions, irradiance steps and a temperature ramp.

Panel: a 100 W monocrystalline panel (Sunshine Solar, 18 V rated), the panel used in my
final-year project on automated solar panel cleaning.

## What is in this repository

| File | What it does |
|---|---|
| `pv_model.py` | Single-diode panel model, fitting of Rs and Rsh, figures F1 and F2 |
| `duty_sweep.py` | Averaged buck converter model and the duty-cycle sweep (figure F3) |
| `mppt.py` | Controllers (fixed duty, P&O) and the closed-loop simulation |
| `compare.py` | Scenarios S1 to S4, metrics, `results/T1_metrics.csv`, figure F4 |
| `panel_params.md` | Every parameter and where it came from |
| `figures/` | F1 to F4 |
| `results/` | Metrics table (CSV) |

## How to run

```
pip install -r requirements.txt
python pv_model.py      # fits Rs and Rsh, makes F1 and F2
python duty_sweep.py    # duty-cycle sweep, makes F3
python compare.py       # controller comparison, makes F4 and the CSV
```

All files must be in the same folder. The whole set runs in about half a minute on a laptop.

## Model

Panel (single diode, solved numerically for the current at each voltage):

`I = Iph - I0 * (exp((V + I*Rs) / (a*Vt)) - 1) - (V + I*Rs) / Rsh`

with `Iph = (Isc + Ki*(T - 298.15)) * G / 1000` and `Vt = Ns * k * T / q`. `I0` is found from the
open-circuit condition at each temperature. Rs and Rsh are fitted so that the curve passes through
(Vmp, Imp) and the model's maximum power equals the rated 100.08 W.

Buck converter (averaged, continuous conduction, ideal switch, inductor current held at or above zero):

`Cin * dVpv/dt = Ipv(Vpv) - D * iL`

`L * diL/dt = D * Vpv - Vbat - iL * (Rl + Rbat)`

Controllers (sample time 20 ms): A, fixed D = 0.72. B, P&O on the duty cycle with step 0.005 or 0.02:
if the power did not rise, reverse the direction of the last D move. D is limited to 0.20 to 0.95.
The direction is that of the D move, because raising D lowers the panel voltage.

## Results

Model validation. The panel model reproduces the rated maximum power point (100.08 W at about 18.1 V,
5.56 A at 18 V, Isc 5.97 A). The duty-cycle sweep (F3) shows a single power peak of 100.08 W at
D = 0.75. The ideal estimate Vbat/Vmp is 0.722; the peak is slightly higher because the converter
must also supply the voltage lost in the inductor and battery resistances.

Controller comparison (`results/T1_metrics.csv`). MPPT efficiency is the delivered energy divided by
the best possible energy for the conditions at each moment.

| | A fixed D = 0.72 | B P&O step 0.005 | B P&O step 0.02 |
|---|---|---|---|
| S1 steady, efficiency | 98.45% | 99.96% | 99.50% |
| S1 power oscillation, last second | 0 W | 0.05 W | 1.44 W |
| S2 irradiance steps, efficiency | 97.95% | 99.96% | 99.61% |
| S3 temperature ramp 25 to 45 C, efficiency | 92.95% | 99.96% | 99.69% |
| S4 sudden 20 C jump, efficiency (stress test) | 89.21% | 99.76% | 99.55% |
| S4 settling time (1% band) | never | 0.18 s | 0.08 s |

Findings.
- P&O captured about 99.96% of the best power with the small step in every scenario.
- The fixed duty cycle loses most when the temperature changes (92.95% in S3), because the best
  duty cycle moves from about 0.75 at 25 C to about 0.80 at 45 C. It loses less with irradiance
  steps, because the best duty cycle barely moves with sunlight (0.75 to 0.76).
- Step-size trade-off. The small step oscillates much less (0.05 W against 1.44 W). The large step
  recovers faster after a sudden shift (0.08 s against 0.18 s in S4) but never settles within a
  0.5% band because of its oscillation. In the slow scenarios S1 to S3 the small step was never
  slower, so the trade-off only shows in the sudden-jump test.

## Assumptions

- The sticker of the panel was not available. Voc, Isc, Ki, Kv and the diode ideality factor
  (a = 1.3) are typical values for 100 W, 36-cell panels. Vmp and Imp come from the project report.
  The 36 cells were counted on the panel. See `panel_params.md`.
- Rs and Rsh are fitted values, not measurements, and depend on the assumed `a`.
- Battery: fixed 13 V source with 0.05 ohm. Inductor 120 uH (0.02 ohm), input capacitor 470 uF.

## Limitations

- Averaged converter model: no switching ripple. At low duty cycle the real converter would enter
  discontinuous conduction; the model approximates this by holding the inductor current at zero.
- Ideal components apart from the small resistances; no thermal model of the panel (temperature
  is an input); no sensor noise or delay; one panel with uniform irradiance (no partial shading).
- Simulated time is compressed (seconds instead of hours), so energy gains are given in mWh and
  the efficiency percentages are the fairer comparison.
- The best possible power in the metrics is computed from the same model.
- Not done: a PI voltage loop under the P&O outer loop (possible future work).

## References

- M. G. Villalva, J. R. Gazoli, E. R. Filho, "Comprehensive approach to modeling and simulation of
  photovoltaic arrays", IEEE Trans. Power Electronics, 2009.
- T. Esram, P. L. Chapman, "Comparison of photovoltaic array maximum power point tracking techniques",
  IEEE Trans. Energy Conversion, 2007.
- R. W. Erickson, D. Maksimovic, Fundamentals of Power Electronics.
