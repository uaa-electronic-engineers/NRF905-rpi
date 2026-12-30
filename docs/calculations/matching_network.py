#!/usr/bin/env python3
"""Estimate the load impedance the 915 MHz matching network presents to the nRF905.

The chip drives ANT1 and ANT2 differentially. Nordic specifies the optimum load
between those pins as 225 + j210 ohm at 900 MHz. This script solves the network
in two ways:

1. Ideal parts and no layout (ideal=True).
2. Parts plus trace, pad and via parasitics estimated from the KiCad layout.
   `scale` multiplies them, because their exact value is unknown. The VDD_PA
   decoupling keeps its full estimate: scaling it would sweep C3 and C4 through
   a resonance with each other and hide the effect under study.

Traces and part inductance (capacitors and their vias) can also be scaled
separately, to see that neither explains the result alone.

Requires numpy. Add --plot FILE to draw the impedance figure, or --plot-loss FILE
to draw mismatch loss against the share of parasitics (both require matplotlib).
"""
import argparse
import math

import numpy as np

C0 = 299_792_458.0
Z_OPT = 225 + 210j          # nRF905 product specification, section 11.4
H_MM, EPS_R = 1.51, 4.5     # dielectric height and permittivity in the KiCad stackup

# Component values: nRF905 product specification, Table 29 (915 MHz), as fitted.
NOMINAL = dict(C3=33e-12, C4=3.3e-9, C9=5.6e-12, C10=5.6e-12, C12=22e-12,
               C13=4.7e-12, L1=12e-9, L2=10e-9, L3=12e-9)

# Assumptions, not measurements.
Q_IND = 40                  # 0603 inductor quality factor near 915 MHz
ESL = 0.5e-9                # 0603 capacitor series inductance
L_GND = 1.3e-9              # via (about 1.0 nH) plus the short trace that reaches it
COUPLING = 0.8              # differential lines: mutual inductance lowers the total


def microstrip(w, h=H_MM, er=EPS_R):
    """Return (Z0, effective permittivity) for a trace over a ground plane."""
    u = w / h
    e = (er + 1) / 2 + (er - 1) / 2 * (
        (1 + 12 / u) ** -0.5 + (0.04 * (1 - u) ** 2 if u < 1 else 0))
    if u < 1:
        return 60 / math.sqrt(e) * math.log(8 / u + u / 4), e
    return 120 * math.pi / math.sqrt(e) / (u + 1.393 + 0.667 * math.log(u + 1.444)), e


def _ellipk(k):
    a, b = 1.0, math.sqrt(1 - k * k)
    while abs(a - b) > 1e-12:
        a, b = (a + b) / 2, math.sqrt(a * b)
    return math.pi / 2 / a


def coplanar(w, gap, h=H_MM, er=EPS_R):
    """Return (Z0, effective permittivity) for a trace with ground beside and below."""
    k = w / (w + 2 * gap)
    k3 = math.tanh(math.pi * w / 4 / h) / math.tanh(math.pi * (w + 2 * gap) / 4 / h)
    a = _ellipk(k) / _ellipk(math.sqrt(1 - k * k))
    b = _ellipk(k3) / _ellipk(math.sqrt(1 - k3 * k3))
    e = (1 + er * b / a) / (1 + b / a)
    return 60 * math.pi / math.sqrt(e) / (a + b), e


class Circuit:
    """Small nodal solver. Node "0" is ground."""

    def __init__(self, freq):
        self.w, self.nodes, self.parts = 2 * math.pi * freq, {}, []

    def _node(self, name):
        return -1 if name == "0" else self.nodes.setdefault(name, len(self.nodes))

    def impedance(self, a, b, z):
        self.parts.append((self._node(a), self._node(b), 1 / z))

    def line(self, a, b, length_mm, z0_eeff):
        """Add a lossless transmission line as its exact pi equivalent."""
        z0, e = z0_eeff
        theta = self.w * math.sqrt(e) / C0 * max(length_mm, 1e-6) * 1e-3
        self.impedance(a, b, 1j * z0 * math.sin(theta))
        shunt = z0 / (1j * math.tan(theta / 2))
        self.impedance(a, "0", shunt)
        self.impedance(b, "0", shunt)

    def drive(self, plus, minus):
        """Return the node voltages for 1 A driven from minus to plus."""
        n = len(self.nodes)
        y, i = np.zeros((n, n), complex), np.zeros(n, complex)
        for a, b, g in self.parts:
            for p, q in ((a, b), (b, a)):
                if p >= 0:
                    y[p, p] += g
                    if q >= 0:
                        y[p, q] -= g
        i[self.nodes[plus]], i[self.nodes[minus]] = 1, -1
        v = np.linalg.solve(y, i)
        return lambda name: v[self.nodes[name]]


def load_impedance(freq=915e6, scale=0.0, ideal=False, q=Q_IND, r_load=50.0,
                   trace_scale=None, part_scale=None, **parts):
    """Return (impedance between ANT1 and ANT2, fraction of power reaching the load).

    `scale` applies to every parasitic. `trace_scale` (traces and pads) and
    `part_scale` (capacitor and via inductance) override it for one group.
    """
    p = {**NOMINAL, **parts}
    if ideal:
        scale, q, trace_scale, part_scale = 0.0, math.inf, None, None
    t_scale = scale if trace_scale is None else trace_scale
    p_scale = scale if part_scale is None else part_scale
    c, w = Circuit(freq), 2 * math.pi * freq
    thin, pad = microstrip(0.2), microstrip(0.9)

    def cap(value, extra=0.0):
        return 1 / (1j * w * value) + 1j * w * (ESL + extra) * p_scale

    def decoupling(value):
        return 1 / (1j * w * value) + (0 if ideal else 1j * w * (ESL + L_GND))

    def ind(value):
        return 1j * w * value + w * value / q

    def trace(a, b, total_mm, pad_mm, k=1.0):
        mid = a + ">" + b
        c.line(a, mid, (total_mm - pad_mm) * k * t_scale, thin)
        c.line(mid, b, pad_mm * k * t_scale, pad)

    # ANT1 branch: C10 to ground, L3 to VDD_PA (RF ground through C3 and C4).
    trace("ANT1", "p1", 2.10, 0.4, COUPLING)
    trace("p1", "p2", 1.60, 0.8, COUPLING)
    trace("p2", "p3", 1.67, 0.9, COUPLING)
    c.impedance("p2", "0", cap(p["C10"], L_GND))
    c.impedance("p3", "pa1", ind(p["L3"]))
    trace("pa1", "pa2", 1.5, 0.9)
    c.impedance("pa2", "0", decoupling(p["C3"]))
    c.impedance("pa2", "0", decoupling(p["C4"]))
    # ANT2 branch: C9 to ground, then C12 and L2 in series to the output.
    trace("ANT2", "n1", 2.09, 0.4, COUPLING)
    trace("n1", "n2", 1.57, 0.8, COUPLING)
    trace("n2", "n3", 1.60, 0.9, COUPLING)
    c.impedance("n2", "0", cap(p["C9"], L_GND))
    c.impedance("n3", "s1", cap(p["C12"]))
    trace("s1", "s2", 1.68, 0.8)
    c.impedance("s2", "s3", ind(p["L2"]))
    # Output: C13 to ground, 0.6 mm trace, SMA signal pad.
    c.line("s3", "out", 1.55 * t_scale, microstrip(0.6))
    c.impedance("out", "0", cap(p["C13"], L_GND))
    c.line("out", "o1", 0.88 * t_scale, microstrip(0.6))
    c.line("o1", "o2", 1.82 * t_scale, coplanar(0.6, 0.2))
    c.line("o2", "sma", 5.08 * t_scale, coplanar(2.29, 0.2))
    c.impedance("sma", "0", r_load)
    # L1 joins both branches.
    c.impedance("p1", "n1", ind(p["L1"]))

    v = c.drive("ANT1", "ANT2")
    z = v("ANT1") - v("ANT2")
    return z, abs(v("sma")) ** 2 / r_load / z.real


def mismatch_db(z, target=Z_OPT):
    """Power lost because z differs from the optimum load, in dB."""
    gamma = abs((z - target) / (z + target.conjugate()))
    return -10 * math.log10(1 - gamma ** 2)


def output_path_return_loss(freq=915e6):
    """Return loss of the trace and SMA pad between C13 and a 50 ohm load, in dB."""
    z = 50 + 0j
    for length, (z0, e) in ((5.08, coplanar(2.29, 0.2)), (1.82, coplanar(0.6, 0.2)),
                            (0.88, microstrip(0.6))):
        t = 1j * math.tan(2 * math.pi * freq * math.sqrt(e) / C0 * length * 1e-3)
        z = z0 * (z + z0 * t) / (z0 + z * t)
    return -20 * math.log10(abs((z - 50) / (z + 50)))


def tolerance(scale, cap_pf, runs=5000, seed=905):
    """5th and 95th percentile of mismatch for C9/C10 +-cap_pf and other parts +-5 %."""
    rng, out = np.random.default_rng(seed), []
    for _ in range(runs):
        parts = {k: v * rng.uniform(0.95, 1.05) for k, v in NOMINAL.items()}
        for k in ("C9", "C10"):
            parts[k] = NOMINAL[k] + rng.uniform(-cap_pf, cap_pf) * 1e-12
        out.append(mismatch_db(load_impedance(scale=scale, **parts)[0]))
    return np.percentile(out, [5, 95])


def plot(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, muted, blue, orange = "#0b0b0b", "#52514e", "#2a78d6", "#eb6834"
    fig, ax = plt.subplots(figsize=(8, 5.4), dpi=160, facecolor="#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    r, x = np.meshgrid(np.linspace(1, 420, 300), np.linspace(-180, 330, 300))
    z = r + 1j * x
    loss = -10 * np.log10(1 - np.abs((z - Z_OPT) / (z + Z_OPT.conjugate())) ** 2)
    cs = ax.contour(r, x, loss, levels=[0.5, 1, 3], colors="#b9b8b3", linewidths=1)
    ax.clabel(cs, fmt=lambda v: f"{v:g} dB", fontsize=8, colors=muted)
    scales = np.linspace(0, 1, 101)
    path_z = np.array([load_impedance(scale=s)[0] for s in scales])
    ax.plot(path_z.real, path_z.imag, color=blue, lw=2)
    for s, off in ((0, (-26, -4)), (0.5, (-10, 10)), (0.7, (10, 2)), (1, (10, -4))):
        q = load_impedance(scale=s)[0]
        ax.plot(q.real, q.imag, "o", ms=8, color=blue, mec="#fcfcfb", mew=2)
        ax.annotate(f"{s:.0%}", (q.real, q.imag), xytext=off, textcoords="offset points",
                    color=ink, fontsize=9)
    ax.plot(Z_OPT.real, Z_OPT.imag, "D", ms=9, color=orange, mec="#fcfcfb", mew=2)
    ax.annotate("Nordic optimum\n225 + j210 Ω", (225, 210), xytext=(12, -4),
                textcoords="offset points", color=ink, fontsize=9)
    ax.set_xlabel("Resistance (Ω)", color=muted)
    ax.set_ylabel("Reactance (Ω)", color=muted)
    ax.set_title("Simulated load at ANT1/ANT2, 915 MHz", loc="left", color=ink, fontsize=13)
    ax.text(0, -0.17, "Line: 0–100 % of the estimated layout parasitics. "
            "Gray contours: mismatch loss against the optimum.",
            transform=ax.transAxes, color=muted, fontsize=8.5)
    ax.tick_params(colors=muted)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#c9c8c3")
    fig.savefig(path, bbox_inches="tight", facecolor=fig.get_facecolor())


def plot_loss(path):
    """Draw mismatch loss against the share of estimated layout parasitics."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, muted, blue, orange = "#0b0b0b", "#52514e", "#2a78d6", "#eb6834"
    shares = np.linspace(0, 1, 101)
    loss = [mismatch_db(load_impedance(scale=s)[0]) for s in shares]
    fig, ax = plt.subplots(figsize=(8, 5), dpi=160, facecolor="#fcfcfb")
    ax.set_facecolor("#fcfcfb")
    ax.plot(100 * shares, loss, color=blue, lw=2, clip_on=False)
    for s, off, ha in ((0, (8, 8), "left"), (0.6, (0, 14), "center"), (1, (-12, -2), "right")):
        y = mismatch_db(load_impedance(scale=s)[0])
        ax.plot(100 * s, y, "o", ms=9, color=orange if s == 0.6 else blue,
                mec="#fcfcfb", mew=2, clip_on=False, zorder=3)
        ax.annotate(f"{s:.0%}: {y:.1f} dB", (100 * s, y), xytext=off, ha=ha,
                    textcoords="offset points", color=ink, fontsize=10)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 6)
    ax.set_xlabel("Share of the estimated layout parasitics (%)", color=muted)
    ax.set_ylabel("Mismatch loss (dB)", color=muted)
    ax.set_title("Simulated mismatch loss at ANT1/ANT2, 915 MHz", loc="left", color=ink,
                 fontsize=13, pad=14)
    ax.text(0, -0.15, "Loss against Nordic's optimum load, 225 + j210 Ω. Calculated, not "
            "measured:\nthe share that matches the real board is unknown.",
            transform=ax.transAxes, color=muted, fontsize=8.5, va="top")
    ax.grid(axis="y", color="#e6e5e0", lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(colors=muted, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color("#c9c8c3")
    fig.savefig(path, bbox_inches="tight", facecolor=fig.get_facecolor())


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--plot", metavar="FILE", help="write the impedance figure to FILE")
    parser.add_argument("--plot-loss", metavar="FILE", help="write the mismatch loss curve to FILE")
    args = parser.parse_args()

    print(f"Target load at ANT1/ANT2: {Z_OPT:.0f} ohm")
    z, _ = load_impedance(ideal=True)
    print(f"Ideal parts, no layout:   {z:.0f} ohm, mismatch {mismatch_db(z):.1f} dB\n")
    print("Parasitics   Load (ohm)    Mismatch   Dissipation")
    for s in (0, 0.25, 0.5, 0.6, 0.7, 0.8, 1.0):
        z, eff = load_impedance(scale=s)
        print(f"{s:>9.0%}   {z:>10.0f}   {mismatch_db(z):5.1f} dB   {-10 * math.log10(eff):6.1f} dB")
    print("\nMismatch when only one group of parasitics is scaled")
    print("Share        Traces only   Capacitors and vias only")
    for s in (0.6, 1.0):
        t = mismatch_db(load_impedance(trace_scale=s, part_scale=0)[0])
        c = mismatch_db(load_impedance(trace_scale=0, part_scale=s)[0])
        print(f"{s:>5.0%}   {t:14.1f} dB   {c:21.1f} dB")
    print("\nMismatch at 50 % parasitics, 5th to 95th percentile:")
    for tol in (0.1, 0.25):
        lo, hi = tolerance(0.5, tol)
        print(f"  C9, C10 +-{tol:.2f} pF: {lo:.1f} to {hi:.1f} dB")
    print("\nOutput path, characteristic impedance:")
    print(f"  0.6 mm trace inside the keepout:   {microstrip(0.6)[0]:.0f} ohm")
    print(f"  0.6 mm trace beside the pour:      {coplanar(0.6, 0.2)[0]:.0f} ohm")
    print(f"  2.29 mm SMA pad beside the pour:   {coplanar(2.29, 0.2)[0]:.0f} ohm")
    print(f"  2.84 mm microstrip, for reference: {microstrip(2.84)[0]:.0f} ohm")
    print(f"  Return loss, C13 to a 50 ohm load: {output_path_return_loss():.0f} dB")
    if args.plot:
        plot(args.plot)
    if args.plot_loss:
        plot_loss(args.plot_loss)


if __name__ == "__main__":
    main()
