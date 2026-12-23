"""Pruebas de Config y conversión de frecuencia, sin dependencias de hardware."""
import unittest

from nrf905.config import Config, freq_to_channel, channel_to_freq


class TestFreqToChannel(unittest.TestCase):
    def test_freq_to_channel_high_band(self):
        ch, hf = freq_to_channel(915.0)
        self.assertEqual(ch, 351)
        self.assertEqual(hf, 1)
        self.assertAlmostEqual(channel_to_freq(351, 1), 915.0)

        ch, hf = freq_to_channel(947.0)
        self.assertEqual(ch, 511)
        self.assertEqual(hf, 1)
        self.assertAlmostEqual(channel_to_freq(511, 1), 947.0)

    def test_freq_to_channel_low_band(self):
        ch, hf = freq_to_channel(432.9)
        self.assertEqual(ch, 105)
        self.assertEqual(hf, 0)
        self.assertAlmostEqual(channel_to_freq(105, 0), 432.9)


class TestConfigBytes(unittest.TestCase):
    def test_default_config_bytes(self):
        self.assertEqual(Config().to_bytes(), bytes.fromhex("5f0f442020e7e7e7e7db"))

    def test_from_bytes_default_roundtrip(self):
        cfg = Config.from_bytes(Config().to_bytes())
        self.assertEqual(cfg, Config())
        self.assertAlmostEqual(cfg.freq_mhz, 915.0)

    def test_alt_config_roundtrip(self):
        cfg = Config(
            freq_mhz=868.2,
            crc=8,
            rx_addr_width=1,
            tx_addr_width=1,
            rx_address=b"\xA1",
        )
        raw = cfg.to_bytes()
        self.assertEqual(raw, bytes.fromhex("750e112020a10000005b"))
        restored = Config.from_bytes(raw)
        self.assertEqual(restored, cfg)
        self.assertAlmostEqual(restored.freq_mhz, 868.2)


class TestValidationErrors(unittest.TestCase):
    def test_validation_errors(self):
        with self.assertRaises(ValueError):
            freq_to_channel(400.0)
        with self.assertRaises(ValueError):
            Config.from_bytes(b"\x00" * 9)
        with self.assertRaises(ValueError):
            Config(rx_address=b"\x01\x02").validate()
        with self.assertRaises(ValueError):
            Config(crc=7).validate()


if __name__ == "__main__":
    unittest.main()
