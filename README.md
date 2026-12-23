# NRF905-rpi: Python Driver and PCB for the nRF905 Transceiver

- One-line summary: Python driver + 2-layer KiCad board for the nRF905 RF transceiver on Raspberry Pi
- Key facts: nRF905 | 915 MHz examples | SPI + GPIO | Python >= 3.8 | KiCad 10
- Current status in one line: TX demonstrated on hardware; TX-RX link validation pending
- Spanish version: README.es.md

## Demo

- Assembled hardware photo: docs/images/ [TODO: add own photo]
- Fallback image: hardware/exports/pcb-render.png [TODO: export]
- Demo video: https://github.com/user-attachments/assets/9a67ae35-c6f4-4505-bca8-d026af5c612e — transmission demonstration with the Python library [TODO: confirm whether reception is shown]
- Hardware shown: [TODO: custom PCB or commercial module?]

## Features and Status

| Feature | Status | Evidence |
|---|---|---|
| SPI configuration with verification | Implemented (emulated tests) | `Config.to_bytes`/`from_bytes`, `write_config` read-back, `tests/test_config.py`, `docs/reporte_nrf905.pdf` |
| TX | Verified on hardware | Demo video above; `[x] Transmisión (TX) en hardware real` in `README.es.md` |
| RX | Implemented (emulated) | `receive`/`listen` in `src/nrf905/driver.py`; `docs/reporte_nrf905.pdf` Table 9 |
| TX-RX link | Planned | `TX demonstrated on hardware; TX-RX link validation pending` |
| Custom PCB | [TODO: PCB status: designed, fabricated, assembled or tested] | `hardware/kicad/transceiver/Transceptor.kicad_pcb`, `docs/verification-plan.pdf` |

## Block Diagram

- Raspberry Pi <-> SPI/GPIO <-> nRF905 <-> matching network <-> SMA antenna
- [TODO: verify blocks against Transceptor.kicad_sch]

## Hardware and Pinout

### Pin Mapping

Default BCM wiring (`src/nrf905/driver.py`, configurable in `NRF905(...)`):

| nRF905 signal | BCM GPIO | Physical pin | Direction | Voltage |
|---|---|---|---|---|
| VCC (VDD) | - | 1 (3V3) | Power in | 3.3 V |
| GND (VSS) | - | 6 (GND) | Ground | 0 V |
| CSN | GPIO8 / CE0 | 24 | RPi -> nRF905 | 3.3 V |
| SCK | GPIO11 / SCLK | 23 | RPi -> nRF905 | 3.3 V |
| MOSI | GPIO10 | 19 | RPi -> nRF905 | 3.3 V |
| MISO | GPIO9 | 21 | nRF905 -> RPi | 3.3 V |
| PWR (PWR_UP) | GPIO17 | 11 | RPi -> nRF905 | 3.3 V |
| CE (TRX_CE) | GPIO27 | 13 | RPi -> nRF905 | 3.3 V |
| TXEN (TX_EN) | GPIO22 | 15 | RPi -> nRF905 | 3.3 V |
| DR | GPIO24 | 18 | nRF905 -> RPi | 3.3 V |
| AM | GPIO23 (optional) | 16 | nRF905 -> RPi | 3.3 V |
| CD | GPIO25 (optional) | 22 | nRF905 -> RPi | 3.3 V |
| UPCLK (J2 pin 5) | None assigned in driver | - | nRF905 -> RPi | 3.3 V |

- UPCLK is exposed on J2 pin 5 of the schematic (`/UPCLK`) but has no GPIO assigned in the driver.
- [TODO: copy pins from current README and check against schematic]
- [TODO: confirm SMA part, CON-SMA-EDGE-S or Molex 732511153]
- Logic is 3.3 V: do not connect to 5 V. For 915 MHz use the 868/915 MHz module variant; `xtal_mhz` must match the module crystal (16 MHz by default).

### PCB Overview

- 2 layers, 1.6 mm thick; 35.375 x 23.425 mm from the Edge.Cuts rectangle centerline (`hardware/kicad/transceiver/Transceptor.kicad_pcb`, 0.1 mm outline stroke).
- KiCad project: `hardware/kicad/transceiver/` (`Transceptor.kicad_pro`, `Transceptor.kicad_sch`, `Transceptor.kicad_pcb`).
- Exports: hardware/exports/schematic.pdf, hardware/exports/pcb.pdf [TODO: export]
- [TODO: RF band targeted by the matching network]
- [TODO: confirm which PCB revision was fabricated]
- SnapEDA/SnapMagic KiCad libraries are not redistributed: custom symbols, footprints and 3D models for `NRF905` (QFN50P500X500X90-33N), `ABM8AIG-16.000MHZ-12-2Z-T3` and `CON-SMA-EDGE-S` must be imported separately under their own terms; third-party PDFs are kept outside version control.

## Quick Start

### Requirements

- Raspberry Pi 4B (documented model); [TODO: tested model and version] [TODO: confirm tested Raspberry Pi OS version]
- `spidev >= 3.5`, `RPi.GPIO >= 0.7.1`, Python >= 3.8
- Two radio nodes: [TODO: describe TX and RX setup]

### Installation

- Enable SPI (`sudo raspi-config nonint do_spi 0`; `ls /dev/spidev0.*`), clone, install with `python3 -m pip install -e .` [TODO: test exact commands]
- Check: `python3 -c "import spidev, RPi.GPIO, nrf905; print(nrf905.__version__)"`

### Run the Demo

- Start `examples/rx_demo.py`, then `examples/tx_demo.py`
- Shared settings: 915 MHz, 16-byte payload, CRC-16, 16 MHz crystal; TX destination address must equal RX `rx_address`
- Expected output [TODO: paste real terminal output]: `TX #n: OK` / `RX #n: 'hola N'`

### API Overview

```python
from nrf905 import NRF905, Config, PA_P10DBM

cfg = Config(freq_mhz=915.0, pa_power=PA_P10DBM,
             rx_address=b"\xE7\xE7\xE7\xE7",
             rx_payload_len=16, tx_payload_len=16, crc=16, xtal_mhz=16)
with NRF905(cfg) as radio:
    radio.send(b"hola", address=b"\xE7\xE7\xE7\xE7")
    print(radio.receive(timeout=2))
```

- `Config` defaults: `freq_mhz=915.0`, `pa_power=PA_P10DBM`, `rx_reduced_power=False`, `auto_retran=False`, `rx_addr_width=4`, `tx_addr_width=4`, `rx_payload_len=32`, `tx_payload_len=32`, `rx_address=b"\xE7\xE7\xE7\xE7"`, `crc=16`, `xtal_mhz=16`, `clk_out_mhz=None`; methods `validate()`, `to_bytes()`, `from_bytes()`, plus `freq_to_channel()` and `channel_to_freq()`.
- `NRF905` methods: configuration (`write_config`, `read_config`, `read_config_raw`, `write_config_bytes`, `set_frequency`, `set_power`), address/payload (`write_tx_address`, `read_tx_address`, `write_tx_payload`, `read_tx_payload`, `read_rx_payload`), modes (`power_down`, `standby`, `start_rx`, `stop_rx`), transfer (`send`, `retransmit`, `receive`, `listen`), status (`data_ready`, `address_match`, `carrier_detect`), lifecycle (`close`, `with`).
- Frequency: `f = (422.4 + CH_NO/10) * (1 + HFREQ_PLL)` MHz; default 10 config bytes `5F 0F 44 20 20 E7 E7 E7 E7 DB`.

## Repository Structure

```
NRF905-rpi/
├── .gitignore
├── README.md
├── README.es.md
├── pyproject.toml
├── docs/
│   ├── reporte_nrf905.pdf
│   └── verification-plan.pdf
├── examples/
│   ├── rx_demo.py
│   └── tx_demo.py
├── hardware/kicad/transceiver/
│   ├── Transceptor.kicad_pro
│   ├── Transceptor.kicad_sch
│   └── Transceptor.kicad_pcb
├── src/nrf905/
│   ├── __init__.py
│   ├── config.py
│   ├── constants.py
│   └── driver.py
└── tests/
    └── test_config.py
```

- [TODO: add hardware/exports/, hardware/fabrication/ and docs/results/ once approved]

| PCB revision | Driver version | Status |
|---|---|---|
| [TODO: confirm PCB revision] (`rev?` in `.gbrjob`) | 0.1.0 | [TODO: confirm PCB status] |

## Results

- No range, PER or BER measurements exist in the repository yet.
- Table: Test | Conditions | Instrument | Result | Evidence
- [TODO: add measured data only; docs/results/ does not exist yet]
- Link: `docs/reporte_nrf905.pdf` (validation table: emulation verified, real TX-RX link pending)

## Design Decisions

- Driver: separation of `constants.py`, `config.py` and `driver.py`; `spidev`/`RPi.GPIO` are imported only when `NRF905` is instantiated so configuration logic is testable without hardware.
- Configuration read-back after SPI write (`write_config(..., verify=True)` raises `RuntimeError` on mismatch).
- PCB: antenna path, decoupling, crystal [TODO: confirm rationale].
- Pre-fabrication checklist: `docs/verification-plan.pdf` [TODO: confirm checklist items were closed].
- nRF905 datasheet sections: [TODO: add link and section numbers].

## Known Limitations

- `send()` returns `True` when the chip finishes transmitting; the nRF905 does not acknowledge delivery.
- Fixed payload length (padded with zeros; no length field).
- Between two `receive()` calls the module stays in standby and can miss packets.
- `DR` wait uses polling (0.2 ms sleep), not GPIO interrupts.
- [TODO: supported Raspberry Pi models with RPi.GPIO]
- [TODO: untested functions or conditions]

## Team and Contributions

| Member | Contribution | Related files or commits |
|---|---|---|
| Roberto López Rodríguez | [TODO: confirm contribution] | [TODO: add files or commits] |
| Sara Fernández Muñoz | [TODO: confirm contribution] | [TODO: add files or commits] |
| Ángel Daniel Hernández Granados | [TODO: confirm contribution] | [TODO: add files or commits] |

## License

- Project license: [TODO: choose with co-authors]
- Third-party KiCad libraries: SnapEDA/SnapMagic terms apply; libraries and third-party PDFs are not redistributed in this repository [TODO: confirm terms for any bundled third-party files]
