# Hardware: nRF905 Transceiver Board

KiCad source for the 2-layer, 915 MHz nRF905 board. The design follows Nordic's 868/915 MHz single-ended reference circuit and layout. Wiring is in the [main README](../README.md#wiring) and the RF analysis is in [impedance matching](../docs/impedance-matching.md).

## Open the Project

1. Install KiCad 10. The files were saved with version 10.0; earlier major versions cannot open them.
2. Check the installed version under **Help > About KiCad**, or run `kicad-cli version`.
3. Open `hardware/kicad/transceiver/Transceptor.kicad_pro`.

Keep `Transceptor.kicad_pro`, `Transceptor.kicad_sch` and `Transceptor.kicad_pcb` together and do not rename them; they refer to each other by name.

The schematic and board embed every symbol and footprint they use. **You do not need any external library to view, edit, plot or fabricate the board.** KiCad may warn that some libraries are missing.

## Library Sources

| Part | Symbol | Footprint | 3D model |
|---|---|---|---|
| U1, nRF905 | SnapMagic `NRF905` | KiCad `QFN-32-1EP_5x5mm_P0.5mm_EP3.3x3.3mm` | KiCad |
| Y1, ABM8AIG-16.000MHZ-12-2Z-T3 | SnapMagic | SnapMagic `XTAL_ABM8AIG-16.000MHZ-12-2Z-T3` | None assigned |
| J3, SMA | KiCad `Conn_Coaxial` | KiCad `SMA_Molex_73251-1153_EdgeMount_Horizontal` | KiCad |
| J2 and passives | KiCad | KiCad | KiCad |

### Exposed Pad of U1

The KiCad footprint of U1 was edited on purpose: its square exposed pad (pin 33) was removed and rebuilt as three GND polygons with matching mask and paste openings, following the manufacturer's layout example.

- KiCad therefore reports a schematic parity warning for pin 33. It is expected.
- Do not run **Update Footprints from Library** on U1. It would restore the original pad.

## Restore the External Libraries (Optional)

You need these only to update or reuse the SnapMagic parts. SnapMagic (formerly SnapEDA) files are not redistributed in this repository; download them under its terms.

1. Download the KiCad files for [NRF905](https://www.snapeda.com/parts/NRF905/Nordic+Power/view-part/) and [ABM8AIG-16.000MHZ-12-2Z-T3](https://www.snapeda.com/parts/ABM8AIG-16.000MHZ-12-2Z-T3/Abracon/view-part/).
2. Extract them into `hardware/kicad/Libraries/`. Git ignores this folder.
3. In **Preferences > Manage Symbol Libraries > Project Specific Libraries**, add both `.kicad_sym` files with these exact nicknames:
   - `NRF905`
   - `ABM8AIG-16.000MHZ-12-2Z-T3`
4. In **Preferences > Manage Footprint Libraries > Project Specific Libraries**, add the folder that contains the crystal's `.kicad_mod` file with the nickname `ABM8AIG_16_000MHZ_12_2Z_T3`.
5. Use paths that start with `${KIPRJMOD}/../Libraries/`, so that no personal path enters the repository.

If you assign a 3D model to the crystal, check it first: the copy the team downloaded for the 16 MHz part identifies itself internally as an 8 MHz model.

## Design Notes

- **SMA connector:** J3 is an edge-mount Molex 73251-1153. Its signal pad is on the top layer only, and the bottom ground pour continues under it.
- **Decoupling:** VDD pins 4 and 25 have a 33 pF capacitor less than 2 mm away. Pin 17 depends on capacitors 6 mm away or more; add one next to it in the next revision.
- **RF output:** the net named `50_Ohm_RFI/O` is not a 50 Ω line. It is short enough for this to have little effect at 915 MHz; see the [calculation](../docs/impedance-matching.md#output-trace-and-sma-pad).

## Before Fabrication

- Run ERC, and DRC with schematic parity enabled, and resolve or document every result.
- Review the [pre-fabrication checklist](../docs/verification-plan.pdf) (in Spanish). It describes an earlier version of the layout.
- Generate new Gerber and drill files from the current board.
