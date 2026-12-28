# nrf905-rf-driver 

> A Python library that controls the Nordic nRF905 sub-GHz transceiver from embedded Linux, and the 915 MHz board we designed to run it on a Raspberry Pi 4.

![3D render of the nRF905 board](docs/images/board-render.png)

*3D render of the board from KiCad.*

- **Library:** register-level SPI and GPIO driver, with every configuration verified by read-back
- **Board:** 2-layer KiCad design based on Nordic's 915 MHz reference layout, fabricated and hand-soldered
- **RF:** differential-to-50 Ω matching network, analyzed with a reproducible Python model

**Stack:** Embedded Linux · Python · SPI (`spidev`) · GPIO (`RPi.GPIO`) · KiCad 10 · 915 MHz RF

[Versión en español](README.es.md) · [Technical report (in Spanish)](docs/reporte_nrf905.pdf)

## Demo

https://github.com/user-attachments/assets/9a67ae35-c6f4-4505-bca8-d026af5c612e

*`tx_demo.py` running on a Raspberry Pi 4 Model B connected to our board. Each `OK` means the nRF905 raised `DR`, its signal that a packet has been transmitted.*

## Where to Look

| If you work in | Start here |
|---|---|
| Embedded Linux | [`driver.py`](src/nrf905/driver.py), [protocol notes](docs/protocol-notes.md) |
| RF | [Impedance matching](docs/impedance-matching.md), [calculation script](docs/calculations/matching_network.py) |
| PCB or IC layout | [Board design](#board-design), [KiCad project](hardware/README.md) |

## System

```mermaid
flowchart LR
    subgraph PI["Raspberry Pi 4 Model B"]
        DRV["nrf905 library"]
        SPI["spidev"]
        GPIO["RPi.GPIO"]
        PWR["3.3 V supply"]
        DRV --- SPI
        DRV --- GPIO
    end
    subgraph PCB["nRF905 board"]
        J2["Header J2"]
        U1["nRF905"]
        MN["915 MHz matching network"]
        J3["SMA connector"]
        J2 <--> U1
        U1 <-->|"ANT1 / ANT2"| MN
        MN <--> J3
    end
    ANT["915 MHz antenna"]
    SPI <-->|"SPI: CSN, SCK, MOSI, MISO"| J2
    GPIO <-->|"Control: PWR_UP, TRX_CE, TX_EN<br/>Status: DR, AM, CD"| J2
    PWR -->|"3.3 V, GND"| J2
    J3 <--> ANT
```

| Specification | Design value |
|---|---|
| Frequency | 915 MHz (channel 351) |
| Modulation | GFSK, 50 kbps |
| Output power setting | +10 dBm; also −10, −2 and +6 dBm |
| Payload | 1–32 bytes, fixed length, 16-bit CRC |
| SPI | Mode 0, 1 MHz |
| Board | 35.4 × 23.4 mm, 2 layers, 1.6 mm FR-4 |

These are design settings, not measurements.

## The Library

```python
from nrf905 import NRF905, Config

config = Config(freq_mhz=915.0, rx_payload_len=16, tx_payload_len=16)

with NRF905(config) as radio:
    radio.send(b"hola", address=b"\xE7\xE7\xE7\xE7")
    packet = radio.receive(timeout=2)    # None if nothing arrives
```

- **Readable settings, checked registers.** `Config` validates each field and encodes it into the chip's 10 configuration bytes. The driver reads them back and raises an error if they differ, which exposes wiring, power and SPI faults at startup.
- **Testable without hardware.** `spidev` and `RPi.GPIO` load only when a radio is opened, so the configuration logic runs on any computer.
- **Clean shutdown.** Leaving the `with` block powers the radio down and releases SPI and GPIO.

The [protocol notes](docs/protocol-notes.md) cover the register map, frequency equation, SPI commands and every method.

### Quick Start

On a Raspberry Pi 4 with Raspberry Pi OS and Python 3.8 or later:

```bash
sudo raspi-config nonint do_spi 0
sudo apt update
sudo apt install -y git python3-venv python3-dev build-essential

git clone https://github.com/uaa-electronic-engineers/NRF905-rpi.git
cd NRF905-rpi
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .

python3 examples/tx_demo.py
```

With a second node, run `examples/rx_demo.py` on it to listen for the packets.

Run the configuration and simulated driver tests on any computer:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

### Wiring

> [!WARNING]
> The nRF905 is a 3.3 V device; do not connect any pin to 5 V. Attach a 915 MHz antenna or a 50 Ω load before transmitting, and check the radio rules in your country.

| nRF905 signal | J2 pin | BCM GPIO | Pi pin | Direction |
|---|---|---|---|---|
| VDD | 1 | — | 1 (3V3) | Pi → board |
| GND | 13, 14 | — | 6 | — |
| CSN | 12 | GPIO8 / CE0 | 24 | Pi → nRF905 |
| SCK | 11 | GPIO11 | 23 | Pi → nRF905 |
| MOSI | 10 | GPIO10 | 19 | Pi → nRF905 |
| MISO | 9 | GPIO9 | 21 | nRF905 → Pi |
| PWR_UP | 4 | GPIO17 | 11 | Pi → nRF905 |
| TRX_CE | 3 | GPIO27 | 13 | Pi → nRF905 |
| TX_EN | 2 | GPIO22 | 15 | Pi → nRF905 |
| DR | 8 | GPIO24 | 18 | nRF905 → Pi |
| AM (optional) | 7 | GPIO23 | 16 | nRF905 → Pi |
| CD (optional) | 6 | GPIO25 | 22 | nRF905 → Pi |
| UPCLK | 5 | Not connected | — | nRF905 → header |

## Board Design

| Top layer | Bottom layer | 3D view |
|:---:|:---:|:---:|
| ![Top copper layer](docs/images/pcb-layout-top.png) | ![Bottom copper layer](docs/images/pcb-layout-bottom.png) | ![3D view of the board](docs/images/pcb-3d.png) |

[Schematic (PDF)](hardware/exports/schematic.pdf) · [Layout (PDF)](hardware/exports/pcb-layout.pdf) · [Bill of materials](hardware/exports/bom.csv) · [KiCad project](hardware/README.md)

We started from Nordic's 868/915 MHz single-ended reference circuit and layout, then adapted them to a Raspberry Pi header, an edge-mount SMA connector and the parts we could buy.

| Decision | Reason |
|---|---|
| All signals on the top layer, ground pour on the bottom layer | Gives RF and digital signals an uninterrupted return path |
| No top copper pour around the matching network | Avoids stray capacitance on the ANT1 and ANT2 nodes |
| Compact ANT1 and ANT2 branches of nearly equal length | Keeps the differential port balanced |
| 50 ground vias, six under the chip | Lowers ground inductance and conducts heat |
| 22 pF crystal load capacitors | Present about 12 pF to a crystal specified for 12 pF |

## Impedance Matching

The nRF905 needs a differential load of **225 + j210 Ω**, but an antenna is 50 Ω and single-ended. Seven parts bridge the two. The analysis solves the network step by step, then models it with the trace lengths of our own board.

![Simulated load at the antenna port as layout parasitics increase](docs/images/matching-impedance.png)

- With ideal parts, the chip sees 95 + j75 Ω, about 1.5 dB from the optimum.
- Adding a moderate share of the estimated trace and via inductance brings the load within 0.5 dB. Adding all of it moves the load away again.
- The layout is therefore part of the matching network, which is why we kept Nordic's placement as well as its values.

These results are simulated. The [full analysis](docs/impedance-matching.md) includes each step, the assumptions and the output trace.

## Status

| Feature | Status | Evidence |
|---|---|---|
| Configuration encoding | Tested | [`tests/test_config.py`](tests/test_config.py) |
| SPI configuration with read-back | Working on hardware | `tx_demo.py` verifies all registers before it transmits |
| Packet transmission | Working on hardware | Demo video |
| Packet reception | Implemented, tested with simulated SPI and GPIO | [`tests/test_driver.py`](tests/test_driver.py) |
| Two-node link, range and output power | Not measured | — |

### Known Limitations

- `send()` confirms that the chip finished transmitting, not that another node received the packet. The nRF905 has no acknowledgment.
- Payloads have a fixed length and are padded with zeros.
- The radio returns to standby between `receive()` calls and can miss packets in that gap.
- The driver polls `DR` every 0.2 ms instead of using GPIO interrupts.
- VDD pin 17 has no decoupling capacitor of its own; the nearest one is 6 mm away.

### Next Steps

- Replace `DR` polling with GPIO edge events
- Check the matching network with an electromagnetic simulation
- Add a decoupling capacitor at VDD pin 17 in the next board revision

## Repository

```text
├── src/nrf905/            Python library
├── examples/              Transmit and receive demos
├── tests/                 Configuration and simulated driver tests
├── hardware/              KiCad project and exports
└── docs/                  Protocol notes, impedance matching, report
```

## Team

- **Python driver:** Sara Fernández Muñoz, Ángel Daniel Hernández Granados and Roberto López Rodríguez
- **Board:** the three above, Rafael Odin Jiménez de Luna and Jonathan Anderson Rivera

Built for the Communication Systems course in Electronics Engineering, Universidad Autónoma de Aguascalientes.

## License

Released under the [MIT License](LICENSE). Third-party component libraries keep their own terms.
