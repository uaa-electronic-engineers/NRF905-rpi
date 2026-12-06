"""Clase NRF905: control de GPIO (modos) y SPI (registros/payload) en Raspberry Pi.

Conexion por defecto (numeracion BCM, logica 3.3 V, NO usar 5 V):

    nRF905   RPi 4B
    VCC      3V3 (pin 1)
    GND      GND
    CSN      GPIO8  / CE0   (lo maneja spidev)
    SCK      GPIO11 / SCLK
    MOSI     GPIO10
    MISO     GPIO9
    PWR      GPIO17
    CE       GPIO27  (TRX_CE)
    TXEN     GPIO22
    DR       GPIO24
    AM       GPIO23  (opcional)
    CD       GPIO25  (opcional)

Modos (PWR_UP, TRX_CE, TX_EN):
    0 x x -> Power down
    1 0 x -> Standby (SPI activo; aqui se carga payload/config)
    1 1 0 -> RX (ShockBurst)
    1 1 1 -> TX (ShockBurst)
"""
import time
from typing import Optional
from .config import Config, freq_to_channel
from .constants import (
    CHANNEL_CONFIG, R_CONFIG, R_RX_PAYLOAD, R_TX_ADDRESS, R_TX_PAYLOAD,
    W_CONFIG, W_TX_ADDRESS, W_TX_PAYLOAD, CONFIG_LEN,
)


class NRF905:
    def __init__(self, config: Optional[Config] = None, spi_bus: int = 0,
                 spi_dev: int = 0, spi_hz: int = 1_000_000,
                 pwr_pin: int = 17, ce_pin: int = 27, txen_pin: int = 22,
                 dr_pin: int = 24, am_pin: Optional[int] = 23):
        import spidev
        import RPi.GPIO as GPIO
        self._G = GPIO
        self.pwr, self.ce, self.txen = pwr_pin, ce_pin, txen_pin
        self.dr, self.am, self.cd = dr_pin, am_pin, cd_pin
        self.config = config or Config()
        self._powered = False

        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BCM)
        for p in (self.pwr, self.ce, self.txen):
            GPIO.setup(p, GPIO.OUT, initial=GPIO.LOW)
        for p in (self.dr, self.am, self.cd):
            if p is not None:
                GPIO.setup(p, GPIO.IN)

        self.spi = spidev.SpiDev()
        self.spi.open(spi_bus, spi_dev)    # CSN = CE0/CE1, lo conmuta spidev
        self.spi.max_speed_hz = spi_hz
        self.spi.mode = 0
        self.spi.bits_per_word = 8

        self.standby()

    # ----------------------------------------------------------- bajo nivel
    def _xfer(self, data) -> bytes:
        return bytes(self.spi.xfer2(list(data)))

    def _wait_high(self, pin: int, timeout: Optional[float]) -> bool:
        t0 = time.monotonic()
        while not self._G.input(pin):
            if timeout is not None and time.monotonic() - t0 >= timeout:
                return False
            time.sleep(0.0002)
        return True

    # ---------------------------------------------------------------- modos
    def power_down(self) -> None:
        self._G.output(self.ce, 0)
        self._G.output(self.pwr, 0)
        self._powered = False

    def standby(self) -> None:
        self._G.output(self.ce, 0)
        self._G.output(self.pwr, 1)
        if not self._powered:
            time.sleep(0.004)              # Tpd2sby = 3 ms
            self._powered = True

    def start_rx(self) -> None:
        """Entra a modo RX (ShockBurst). Standby -> RX tarda <= 650 us."""
        self._G.output(self.pwr, 1)
        self._G.output(self.txen, 0)
        if not self._powered:
            time.sleep(0.004)
            self._powered = True
        self._G.output(self.ce, 1)

    def stop_rx(self) -> None:
        self.standby()


    # ---------------------------------------------------------------- cierre
    def close(self) -> None:
        try:
            self.power_down()
        finally:
            self.spi.close()
            pins = [p for p in (self.pwr, self.ce, self.txen, self.dr,
                                self.am, self.cd) if p is not None]
            self._G.cleanup(pins)

    def __enter__(self) -> "NRF905":
        return self

    def __exit__(self, *exc) -> None:
        self.close()
