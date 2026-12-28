"""Pruebas del driver con spidev y RPi.GPIO simulados. No validan el enlace RF."""
import sys
import types
import unittest
from unittest import mock

from nrf905 import NRF905, Config, PA_M10DBM

PWR, CE, TXEN, DR, AM, CD = 17, 27, 22, 24, 23, 25


class FakeRadio:
    """Modelo minimo del nRF905: registros, payloads y pines."""

    def __init__(self):
        self.regs = bytearray(10)
        self.tx_addr = bytes(4)
        self.tx_payload = b""
        self.rx_payload = b""
        self.pins = {p: 0 for p in (PWR, CE, TXEN, DR, AM, CD)}
        self.sent = []
        self.incoming = None        # paquete que llega al entrar a RX
        self.tx_works = True
        self.corrupt_config = False
        self.spi_modes = []         # valor de CE en cada transferencia
        self.spi_closed = False
        self.cleaned = None

    def output(self, pin, value):
        rising = pin == CE and value and not self.pins[CE]
        self.pins[pin] = int(value)
        if not rising or not self.pins[PWR]:
            return
        if self.pins[TXEN]:
            if self.tx_works:
                self.sent.append((self.tx_addr, self.tx_payload))
                self.pins[DR] = 1
        elif self.incoming is not None:
            self.rx_payload, self.incoming = self.incoming, None
            self.pins[DR] = 1

    def transfer(self, data):
        self.spi_modes.append(self.pins[CE])
        cmd, body = data[0], bytes(data[1:])
        if cmd & 0xF0 == 0x00:
            start = cmd & 0x0F
            self.regs[start:start + len(body)] = body
            return [0] * len(data)
        if cmd & 0xF0 == 0x10:
            start = cmd & 0x0F
            out = bytearray(self.regs[start:start + len(body)])
            if self.corrupt_config:
                out[0] ^= 0xFF
        elif cmd == 0x20:
            self.tx_payload, out = body, body
            self.pins[DR] = 0
        elif cmd == 0x21:
            out = self.tx_payload
        elif cmd == 0x22:
            self.tx_addr, out = body, body
        elif cmd == 0x23:
            out = self.tx_addr
        elif cmd == 0x24:
            out = self.rx_payload
            self.pins[DR] = 0
        elif cmd & 0xF0 == 0x80:
            self.regs[0] = body[0]
            self.regs[1] = (self.regs[1] & 0xF0) | (cmd & 0x0F)
            out = body
        else:
            raise AssertionError(f"comando SPI desconocido: {cmd:#x}")
        return [0] + list(out)


def fake_modules(chip):
    gpio = types.ModuleType("RPi.GPIO")
    gpio.BCM, gpio.OUT, gpio.IN, gpio.LOW = "BCM", "OUT", "IN", 0
    gpio.setwarnings = gpio.setmode = lambda *_: None
    gpio.setup = lambda *_, **__: None
    gpio.output = chip.output
    gpio.input = lambda pin: chip.pins[pin]
    gpio.cleanup = lambda pins: setattr(chip, "cleaned", pins)
    rpi = types.ModuleType("RPi")
    rpi.GPIO = gpio

    class SpiDev:
        def open(self, bus, dev):
            pass

        def xfer2(self, data):
            return chip.transfer(data)

        def close(self):
            chip.spi_closed = True

    spidev = types.ModuleType("spidev")
    spidev.SpiDev = SpiDev
    return {"RPi": rpi, "RPi.GPIO": gpio, "spidev": spidev}


class DriverTest(unittest.TestCase):
    def setUp(self):
        self.chip = FakeRadio()
        patcher = mock.patch.dict(sys.modules, fake_modules(self.chip))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.cfg = Config(rx_payload_len=16, tx_payload_len=16)

    def test_config_is_written_and_read_back(self):
        with NRF905(self.cfg) as radio:
            self.assertEqual(bytes(self.chip.regs), self.cfg.to_bytes())
            self.assertEqual(radio.read_config(), self.cfg)

    def test_config_mismatch_raises(self):
        self.chip.corrupt_config = True
        with self.assertRaises(RuntimeError):
            NRF905(self.cfg)

    def test_send_loads_address_and_padded_payload(self):
        with NRF905(self.cfg) as radio:
            self.assertTrue(radio.send(b"hola", address=b"\x11\x22\x33\x44"))
            self.assertEqual(self.chip.pins[CE], 0)
            self.assertEqual(self.chip.pins[TXEN], 0)
        self.assertEqual(self.chip.sent,
                         [(b"\x11\x22\x33\x44", b"hola".ljust(16, b"\x00"))])
        self.assertNotIn(1, self.chip.spi_modes)     # SPI solo en standby

    def test_send_times_out_without_data_ready(self):
        self.chip.tx_works = False
        with NRF905(self.cfg) as radio:
            self.assertFalse(radio.send(b"hola", timeout=0.01))
            self.assertEqual(self.chip.pins[CE], 0)

    def test_send_rejects_long_payload(self):
        with NRF905(self.cfg) as radio:
            with self.assertRaises(ValueError):
                radio.send(b"x" * 17)
        self.assertEqual(self.chip.sent, [])

    def test_receive_returns_packet_in_standby(self):
        packet = b"hola 1".ljust(16, b"\x00")
        self.chip.incoming = packet
        with NRF905(self.cfg) as radio:
            self.assertEqual(radio.receive(timeout=0.01), packet)
            self.assertEqual(self.chip.pins[CE], 0)
            self.assertFalse(radio.data_ready())
        self.assertNotIn(1, self.chip.spi_modes)

    def test_receive_timeout_returns_none(self):
        with NRF905(self.cfg) as radio:
            self.assertIsNone(radio.receive(timeout=0.01))
            self.assertEqual(self.chip.pins[CE], 0)

    def test_frequency_and_power_change(self):
        with NRF905(self.cfg) as radio:
            radio.set_frequency(868.0)
            radio.set_power(PA_M10DBM)
            restored = radio.read_config()
        self.assertAlmostEqual(restored.freq_mhz, 868.0)
        self.assertEqual(restored.pa_power, PA_M10DBM)

    def test_context_manager_releases_hardware(self):
        with NRF905(self.cfg):
            pass
        self.assertEqual(self.chip.pins[PWR], 0)
        self.assertTrue(self.chip.spi_closed)
        self.assertEqual(set(self.chip.cleaned), {PWR, CE, TXEN, DR, AM, CD})


if __name__ == "__main__":
    unittest.main()
