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
                 dr_pin: int = 24, am_pin: Optional[int] = 23,
                 cd_pin: Optional[int] = 25, write_cfg: bool = True):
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
        if write_cfg:
            self.write_config(self.config)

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

    # ------------------------------------------------------- configuracion
    def write_config(self, cfg: Optional[Config] = None, verify: bool = True) -> None:
        cfg = cfg or self.config
        raw = cfg.to_bytes()
        self.standby()
        self._xfer([W_CONFIG | 0] + list(raw))
        if verify:
            rb = self.read_config_raw()
            if rb != raw:
                raise RuntimeError(
                    f"Verificacion de config fallo: escrito={raw.hex()} leido={rb.hex()} "
                    "(revisar cableado, 3V3, CSN/CE0, SPI habilitado)")
        self.config = cfg

    def read_config_raw(self, start: int = 0, length: int = CONFIG_LEN) -> bytes:
        return self._xfer([R_CONFIG | start] + [0] * length)[1:]

    def read_config(self) -> Config:
        return Config.from_bytes(self.read_config_raw())

    def write_config_bytes(self, start: int, data: bytes) -> None:
        """Escritura parcial de los registros de configuracion (RAW)."""
        if not 0 <= start < CONFIG_LEN or start + len(data) > CONFIG_LEN:
            raise ValueError("rango de registros invalido")
        self.standby()
        self._xfer([W_CONFIG | start] + list(data))

    def _channel_config(self) -> None:
        ch, hf = freq_to_channel(self.config.freq_mhz)
        b0 = CHANNEL_CONFIG | (self.config.pa_power << 2) | (hf << 1) | (ch >> 8)
        self._xfer([b0, ch & 0xFF])

    def set_frequency(self, freq_mhz: float) -> None:
        self.config.freq_mhz = freq_mhz
        self._channel_config()

    def set_power(self, pa_power: int) -> None:
        self.config.pa_power = pa_power
        self._channel_config()

    # ------------------------------------------------- direccion y payload
    def write_tx_address(self, addr: bytes) -> None:
        if len(addr) != self.config.tx_addr_width:
            raise ValueError("len(addr) != tx_addr_width")
        self.standby()
        self._xfer([W_TX_ADDRESS] + list(addr))

    def read_tx_address(self) -> bytes:
        w = self.config.tx_addr_width
        return self._xfer([R_TX_ADDRESS] + [0] * w)[1:]

    def write_tx_payload(self, data: bytes) -> None:
        n = self.config.tx_payload_len
        if len(data) > n:
            raise ValueError(f"payload ({len(data)} B) > tx_payload_len ({n} B)")
        self.standby()
        self._xfer([W_TX_PAYLOAD] + list(bytes(data).ljust(n, b"\x00")))

    def read_tx_payload(self) -> bytes:
        n = self.config.tx_payload_len
        return self._xfer([R_TX_PAYLOAD] + [0] * n)[1:]

    def read_rx_payload(self) -> bytes:
        """Lee el payload RX (limpia DR y AM). Llamar con CE=0 (standby)."""
        n = self.config.rx_payload_len
        return self._xfer([R_RX_PAYLOAD] + [0] * n)[1:]

    # ----------------------------------------------------------- pines estado
    def data_ready(self) -> bool:
        return bool(self._G.input(self.dr))

    def address_match(self) -> Optional[bool]:
        return None if self.am is None else bool(self._G.input(self.am))

    def carrier_detect(self) -> Optional[bool]:
        return None if self.cd is None else bool(self._G.input(self.cd))

    # --------------------------------------------------------------- TX / RX
    def send(self, data: bytes, address: Optional[bytes] = None,
             timeout: float = 0.1) -> bool:
        """Carga payload (y direccion destino si se da) y transmite.
        Bloquea hasta DR (fin de TX). True si TX completo."""
        self.standby()
        if self.data_ready():              # RX pendiente sin leer: descartar
            self.read_rx_payload()
        if address is not None:
            self.write_tx_address(address)
        self.write_tx_payload(data)
        return self._transmit(timeout)

    def retransmit(self, timeout: float = 0.1) -> bool:
        """Reenvia el payload/direccion ya cargados."""
        self.standby()
        return self._transmit(timeout)

    def _transmit(self, timeout: float) -> bool:
        self._G.output(self.txen, 1)
        self._G.output(self.ce, 1)         # dispara TX
        ok = self._wait_high(self.dr, timeout)
        self._G.output(self.ce, 0)         # standby
        self._G.output(self.txen, 0)
        return ok

    def receive(self, timeout: Optional[float] = None) -> Optional[bytes]:
        """Escucha hasta recibir un paquete valido (direccion + CRC) o timeout.
        Retorna rx_payload_len bytes, o None si hubo timeout.
        Termina en standby."""
        self.start_rx()
        if not self._wait_high(self.dr, timeout):
            self.standby()
            return None
        self.standby()                     # CE=0 antes de leer por SPI
        return self.read_rx_payload()

    def listen(self):
        """Generador de paquetes recibidos (bloqueante)."""
        while True:
            yield self.receive()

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
