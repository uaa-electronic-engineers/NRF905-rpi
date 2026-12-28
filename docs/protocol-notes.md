# nRF905 Protocol Notes and Driver Reference

Register-level details and the full API of the `nrf905` package, version 0.1.0. For setup and wiring, start with the [README](../README.md).

## Operating Modes

Three pins select the mode. The driver performs payload, address and configuration transfers in standby.

| PWR_UP | TRX_CE | TX_EN | Mode | Driver method |
|:---:|:---:|:---:|---|---|
| 0 | X | X | Power down | `power_down()` |
| 1 | 0 | X | Standby | `standby()`, `stop_rx()` |
| 1 | 1 | 0 | ShockBurst receive | `start_rx()` |
| 1 | 1 | 1 | ShockBurst transmit | `send()`, `retransmit()` |

The driver waits 4 ms when it leaves power down; the chip needs 3 ms. Standby to TX or RX takes up to 650 µs.

## Carrier Frequency

```text
f = (422.4 + CH_NO/10) * (1 + HFREQ_PLL)   [MHz]
```

`CH_NO` is a 9-bit channel number (0–511) and `HFREQ_PLL` selects the band.

| `HFREQ_PLL` | Range | Step |
|:---:|---|---|
| 0 | 422.4–473.5 MHz | 0.1 MHz |
| 1 | 844.8–947.0 MHz | 0.2 MHz |

Example for 915 MHz: `CH_NO = (915 / 2 - 422.4) * 10 = 351 = 0x15F`, with `HFREQ_PLL = 1`.

`freq_to_channel()` rounds to the nearest channel, so a frequency between two steps is adjusted without a warning.

## Configuration Registers

The default `Config()` encodes to `5F 0F 44 20 20 E7 E7 E7 E7 DB`:

| Byte | Fields | Default | Meaning |
|:---:|---|:---:|---|
| 0 | `CH_NO[7:0]` | `5F` | Channel, low byte |
| 1 | `AUTO_RETRAN[5]`, `RX_RED_PWR[4]`, `PA_PWR[3:2]`, `HFREQ_PLL[1]`, `CH_NO[8]` in bit 0 | `0F` | +10 dBm, high band, channel bit 8 set |
| 2 | `TX_AFW[6:4]`, `RX_AFW[2:0]` | `44` | 4-byte TX and RX addresses |
| 3 | `RX_PW[5:0]` | `20` | 32-byte RX payload |
| 4 | `TX_PW[5:0]` | `20` | 32-byte TX payload |
| 5–8 | `RX_ADDRESS` | `E7 E7 E7 E7` | Address of this node |
| 9 | `CRC_MODE[7]`, `CRC_EN[6]`, `XOF[5:3]`, `UP_CLK_EN[2]`, `UP_CLK_FREQ[1:0]` | `DB` | 16-bit CRC, 16 MHz crystal, clock output off |

The default configuration turns the `UPCLK` output off. Set `clk_out_mhz` to enable it.

## SPI Commands

The driver opens SPI bus 0, device 0, in mode 0 at 1 MHz. Each command is one transfer; the first byte returned belongs to the command byte and is discarded.

| Command | Code | Driver method |
|---|---|---|
| `W_CONFIG` | `0x00 \| A` | `write_config()`, `write_config_bytes()` |
| `R_CONFIG` | `0x10 \| A` | `read_config()`, `read_config_raw()` |
| `W_TX_PAYLOAD` | `0x20` | `write_tx_payload()` |
| `R_TX_PAYLOAD` | `0x21` | `read_tx_payload()` |
| `W_TX_ADDRESS` | `0x22` | `write_tx_address()` |
| `R_TX_ADDRESS` | `0x23` | `read_tx_address()` |
| `R_RX_PAYLOAD` | `0x24` | `read_rx_payload()` |
| `CHANNEL_CONFIG` | `0x80 \| PPHC`, then `CH_NO[7:0]` | `set_frequency()`, `set_power()` |

`A` is the first register to access, from 0 to 9. `PPHC` packs `PA_PWR`, `HFREQ_PLL` and `CH_NO[8]`.

## Transmit and Receive Sequences

**`send()`**

1. Enter standby and discard any unread received packet.
2. Load the destination address, if one was given.
3. Load the payload, padded with zeros to `tx_payload_len`.
4. Raise `TX_EN` and `TRX_CE` to start the transmission.
5. Wait for `DR` or the timeout, then return to standby.

**`receive()`**

1. Lower `TX_EN` and raise `TRX_CE`.
2. Wait for `DR`, which the chip raises only for a matching address and a valid CRC.
3. Return to standby, then read the payload, which also clears `DR` and `AM`.

Both nodes need the same frequency, payload length, CRC mode and crystal setting. The destination address of the transmitter must equal the receiver's `rx_address`, byte for byte.

## API Reference

### `Config`

| Field | Default | Accepted values |
|---|---|---|
| `freq_mhz` | `915.0` | 422.4–473.5 or 844.8–947.0 |
| `pa_power` | `PA_P10DBM` | `PA_M10DBM`, `PA_M2DBM`, `PA_P6DBM`, `PA_P10DBM` |
| `rx_reduced_power` | `False` | Lower receive current, lower sensitivity |
| `auto_retran` | `False` | Repeats the packet while `TRX_CE` and `TX_EN` stay high |
| `rx_addr_width`, `tx_addr_width` | `4` | 1 or 4 bytes |
| `rx_payload_len`, `tx_payload_len` | `32` | 1–32 bytes |
| `rx_address` | `b"\xE7\xE7\xE7\xE7"` | Exactly `rx_addr_width` bytes |
| `crc` | `16` | 0 (off), 8 or 16 bits |
| `xtal_mhz` | `16` | 4, 8, 12, 16 or 20; must match the crystal fitted |
| `clk_out_mhz` | `None` | `None` (off), 4, 2, 1 or 0.5 |

| Method or function | Purpose |
|---|---|
| `Config.validate()` | Raises `ValueError` for an invalid field |
| `Config.to_bytes()` | Validates and returns the 10 configuration bytes |
| `Config.from_bytes(raw)` | Builds a `Config` from 10 bytes |
| `freq_to_channel(freq_mhz)` | Returns `(CH_NO, HFREQ_PLL)`; raises `ValueError` if out of range |
| `channel_to_freq(ch, hfreq)` | Returns the frequency in MHz |

### `NRF905` Constructor

```python
NRF905(config=None, spi_bus=0, spi_dev=0, spi_hz=1_000_000,
       pwr_pin=17, ce_pin=27, txen_pin=22, dr_pin=24,
       am_pin=23, cd_pin=25, write_cfg=True)
```

Pins use BCM numbering. Pass `am_pin=None` or `cd_pin=None` when those signals are not wired. With `write_cfg=True`, the constructor writes and verifies the configuration.

### `NRF905` Methods

| Group | Method | Behavior |
|---|---|---|
| Configuration | `write_config(cfg=None, verify=True)` | Writes all 10 bytes; raises `RuntimeError` if the read-back differs |
| | `read_config()` | Returns the chip configuration as a `Config` |
| | `read_config_raw(start=0, length=10)` | Returns raw configuration bytes |
| | `write_config_bytes(start, data)` | Writes selected registers; no read-back and no update of `radio.config` |
| | `set_frequency(freq_mhz)` | Changes the frequency with `CHANNEL_CONFIG`; no read-back |
| | `set_power(pa_power)` | Changes the output power with `CHANNEL_CONFIG`; no read-back |
| Address and payload | `write_tx_address(addr)` | Sets the destination address |
| | `read_tx_address()` | Reads the destination address |
| | `write_tx_payload(data)` | Loads a payload and pads it with zeros; raises `ValueError` if too long |
| | `read_tx_payload()` | Reads the loaded payload |
| | `read_rx_payload()` | Reads the received payload; call it in standby |
| Modes | `power_down()`, `standby()`, `start_rx()`, `stop_rx()` | Select the operating mode |
| Transfer | `send(data, address=None, timeout=0.1)` | Returns `True` when transmission ends, `False` on timeout |
| | `retransmit(timeout=0.1)` | Sends the loaded payload again |
| | `receive(timeout=None)` | Returns `rx_payload_len` bytes, or `None` on timeout |
| | `listen()` | Yields received packets until interrupted |
| Status | `data_ready()` | State of `DR` |
| | `address_match()`, `carrier_detect()` | State of `AM` and `CD`, or `None` if the pin is not configured |
| Lifecycle | `close()` | Powers down and releases SPI and GPIO; called automatically by `with` |

To change the receive address at run time, update the configuration and write it again:

```python
radio.config.rx_address = b"\x01\x02\x03\x04"
radio.write_config()
```

## Source

Nordic Semiconductor, *nRF905 Single-chip 433/868/915 MHz Transceiver Product Specification*. The register map and timing values also appear in the [technical report](reporte_nrf905.pdf) (in Spanish).
