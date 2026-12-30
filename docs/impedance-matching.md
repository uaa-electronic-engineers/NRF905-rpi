# 915 MHz Impedance Matching

How the board connects the differential nRF905 antenna port to a 50 Ω SMA connector, and what the calculation says about it. **Every number here is calculated or simulated. Nothing has been measured.**

## The Problem

An antenna or cable is a 50 Ω single-ended load. The nRF905 is a differential part with a different optimum:

| Quantity | Value | Source |
|---|---|---|
| Allowed load between ANT1 and ANT2 | 200–700 Ω | nRF905 specification, section 11.4 |
| Optimum differential load at 900 MHz | 225 + j210 Ω | nRF905 specification, section 11.4 |
| Load at the board edge | 50 Ω, single-ended | SMA connector |

The optimum is easier to picture as parallel parts: 225 + j210 Ω equals 421 Ω in parallel with 78 nH at 915 MHz. The resistance is close to the 400 Ω load Nordic uses to specify output power. The inductance cancels about 0.39 pF, which is a plausible output capacitance for the chip.

## The Network

The topology and values follow Nordic's 868/915 MHz single-ended reference design (Figure 15 and Table 29). The layout follows Nordic's example for the same circuit.

```mermaid
flowchart LR
    A1["ANT1"] --- P(("node P"))
    A2["ANT2"] --- N(("node N"))
    P ---|"L1 12 nH"| N
    P ---|"C10 5.6 pF"| G1["GND"]
    P ---|"L3 12 nH"| V["VDD_PA<br/>RF ground through C3, C4"]
    N ---|"C9 5.6 pF"| G2["GND"]
    N ---|"C12 22 pF + L2 10 nH"| O(("output"))
    O ---|"C13 4.7 pF"| G3["GND"]
    O --- J["SMA, 50 Ω"]
```

| Part | Job |
|---|---|
| L1 | Resonates with the rest of the network and raises the resistance seen by the chip |
| L3, C10 | Load ANT1; L3 also carries DC from `VDD_PA` to the output stage |
| C9 | Loads ANT2 |
| C12 | Blocks DC, so the antenna connector carries no bias |
| L2, C13 | Low-pass section that transforms the 50 Ω load and attenuates harmonics |

## Calculation with Ideal Parts

At 915 MHz, working from the antenna back to the chip:

| Step | Impedance (Ω) |
|---|---|
| 50 Ω in parallel with C13 (−j37.0) | 17.7 − j23.9 |
| Add L2 (+j57.5) and C12 (−j7.9) in series | 17.7 + j25.7 |
| In parallel with C9 (−j31.1): ANT2 to ground | 49.9 − j15.9 |
| L3 (+j69.0) in parallel with C10 (−j31.1): ANT1 to ground | −j56.5 |
| ANT1 and ANT2 branches in series | 49.9 − j72.4 |
| In parallel with L1 (+j69.0): **load seen by the chip** | **95 + j75** |

The ideal result is not the target. It costs about 1.5 dB against 225 + j210 Ω. The last step explains why this is not the final answer: L1 (+j69) nearly cancels the reactance of the other branch (−j72). Close to resonance, a small extra inductance moves the result a long way, and a real board always adds some.

## Effect of the Layout

The script adds the parasitics of this board, using trace lengths and widths read from the KiCad file: about 5.3 mm of copper on each side of the differential port, plus capacitor and via inductance.

![Simulated load at the antenna port as layout parasitics increase](images/matching-impedance.png)

| Share of estimated parasitics | Load (Ω) | Mismatch loss |
|---:|---:|---:|
| 0 % | 98 + j71 | 1.5 dB |
| 25 % | 101 + j88 | 1.2 dB |
| 50 % | 156 + j116 | 0.4 dB |
| 60 % | 215 + j110 | 0.2 dB |
| 70 % | 292 + j39 | 0.5 dB |
| 80 % | 273 − j111 | 1.5 dB |
| 100 % | 66 − j132 | 5.3 dB |

The same results as mismatch loss, in steps of 1 %:

![Simulated mismatch loss as layout parasitics increase](images/mismatch-loss.png)

The parasitics are traces and pads plus the series inductance of the capacitors and their vias. Neither group explains the result alone:

| Parasitics included | At 60 % | At 100 % |
|---|---:|---:|
| Traces and pads only | 1.2 dB | 0.7 dB |
| Capacitor and via inductance only | 1.0 dB | 0.6 dB |
| Both | 0.2 dB | 5.3 dB |

The losses do not add up because the network is close to resonance: each group moves the load part of the way, and together they carry it past the optimum.

What this shows:

- **The layout is part of the matching network.** Parasitics between 50 % and 70 % of the estimate bring the load close to Nordic's optimum. More than that moves it away quickly.
- **Copying the values is not enough.** The reference design works as a set: parts, distances and vias. That is why this board follows Nordic's placement.
- **The model does not say which row is the real board.** The estimate is too coarse for that. An electromagnetic simulation or a network analyzer measurement would settle it.

At 50 % parasitics, random part tolerances (±5 %, with ±0.1 pF on C9 and C10) give a mismatch loss between 0.2 and 0.7 dB in 90 % of simulated boards.

## Output Trace and SMA Pad

| Section, from C13 to the connector | Length | Characteristic impedance |
|---|---:|---:|
| 0.6 mm trace inside the copper keepout | 0.9 mm | 103 Ω |
| 0.6 mm trace beside the top ground pour | 1.8 mm | 63 Ω |
| 2.29 mm SMA pad beside the top ground pour | 5.1 mm | 40 Ω |

None of the three is 50 Ω; a plain 50 Ω microstrip on this stackup would be about 2.8 mm wide. It matters little here. The whole path is under 8 mm, about 4 % of a wavelength, and its high- and low-impedance parts partly cancel. The calculated return loss from C13 to a 50 Ω load is about 39 dB.

For a longer trace, or a higher frequency, the width would have to be corrected.

## Assumptions

- Dielectric: 1.51 mm FR-4 with a relative permittivity of 4.5, as set in the KiCad stackup
- Inductor quality factor: 40
- Capacitor series inductance: 0.5 nH; via and ground trace: 1.3 nH
- Coupling between traces is a single correction factor; component self-resonance is ignored
- The 900 MHz optimum from Nordic is used at 915 MHz

## Reproduce

```bash
python3 -m pip install numpy matplotlib
python3 docs/calculations/matching_network.py --plot docs/images/matching-impedance.png --plot-loss docs/images/mismatch-loss.png
```

## Credits

Simulation by Ángel Daniel Hernández Granados, Sara Fernández Muñoz and Roberto López Rodríguez, using Claude (Anthropic) as a guide.

## Sources

- Nordic Semiconductor, *nRF905 Product Specification*, revision 1.5: sections 11.4 and 11.8, Figures 15 and 17, Table 29
- Nordic Semiconductor, application note nAN900-04, *nRF905 RF and Antenna Layout*
