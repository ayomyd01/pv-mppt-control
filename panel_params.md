# Panel and converter parameters, and where each came from

| Symbol | Value | Source |
|---|---|---|
| Panel | Sunshine Solar, monocrystalline, 100 W, 18 V rated | box of the thesis panel |
| Pmax | 100 W | thesis report and box |
| Vmp | 18 V | thesis report (rated) |
| Imp | 5.56 A | thesis report (Pmax / Vmp) |
| Ns | 36 cells (3 x 12) | counted on the panel |
| Voc | 21.6 V | **assumed** (typical 100 W, 36-cell panel; not on the box) |
| Isc | 5.97 A | **assumed** (typical 100 W, 36-cell panel) |
| Ki | +0.05 %/C | **assumed** (typical) |
| Kv | -0.29 %/C | **assumed** (typical) |
| a (diode ideality factor) | 1.3 | **assumed** |
| Rs | about 0.035 ohm | **fitted** so the model's maximum power equals 100.08 W |
| Rsh | about 311 ohm | **fitted** so the curve passes through (Vmp, Imp) |
| Vbat | 13 V | **assumed** (battery as a fixed source) |
| Rbat | 0.05 ohm | **assumed** |
| L | 120 uH | **assumed** (switching 20 kHz, about 20% ripple) |
| Cin | 470 uF | **assumed** |
| Rl | 0.02 ohm | **assumed** |

The panel sticker was not available, so Voc, Isc and the temperature coefficients are typical
datasheet values for 100 W, 36-cell monocrystalline panels. If the real values are found,
change the dictionary `p` at the top of `pv_model.py` and rerun everything.
