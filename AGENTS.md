# AGENTS.md

Rules for coding agents working in this repository.

## Protected Files

- Do not move, rename, reformat or edit these files unless the user explicitly asks for a hardware change:
  - `hardware/kicad/transceiver/Transceptor.kicad_pro`
  - `hardware/kicad/transceiver/Transceptor.kicad_sch`
  - `hardware/kicad/transceiver/Transceptor.kicad_pcb`
- Run ERC, DRC and exports on a temporary copy outside the repository.
- Do not commit third-party symbols, footprints, 3D models or datasheets.
- `Transceptor/` at the repository root is ignored local material. Do not delete or commit it.

## Facts

- Do not invent measurements, test results, part numbers, PCB revisions, licenses, GitHub handles or team roles.
- Report the two-node TX-RX link as pending until measured evidence is in the repository.
- Do not describe the RF trace as 50 ohm; the net name is a label, not a measurement.
- Present the results in `docs/impedance-matching.md` as simulated, never as measured.
- The missing pin 33 pad on U1 is intentional. Do not "fix" it or update its footprint.

## Code

- Keep `spidev` and `RPi.GPIO` imports inside `NRF905.__init__`, so the package imports on any computer.
- Keep the public API exported from `src/nrf905/__init__.py`; the examples depend on it.
- Run the tests after any change in `src/` or `tests/`:

  ```bash
  PYTHONPATH=src python3 -m unittest discover -s tests -v
  PYTHONPATH=src python3 -c "from nrf905 import NRF905, Config, PA_P10DBM"
  ```

- Do not transmit or run the `examples/` scripts unless the user confirms that an antenna or load is connected.

## Documentation

- Write `README.md` in English. When a fact changes, update `README.es.md` too.
- Link only to files that exist in the repository.
- Name new files in lowercase `kebab-case` English, except conventional names such as `README.md`.

## Git

- Work on a branch and open a pull request; do not push to `main`.
- Use Conventional Commits.
- Do not commit, push, delete branches or rewrite history without approval.
