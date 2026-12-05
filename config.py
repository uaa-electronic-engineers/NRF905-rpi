"""Dataclass Config (registros de configuracion de 10 bytes) y calculo de frecuencia."""
from dataclasses import dataclass
from typing import Optional, Tuple

from .constants import (
    ADDR_WIDTH, ADDR_WIDTH_INV, CH_MAX, CH_STEP_MHZ, CLK_OUT, CLK_OUT_INV,
    CONFIG_LEN, FREQ_BASE_MHZ, HFREQ_MIN_MHZ, MAX_PAYLOAD, PA_P10DBM, XOF,
    XOF_INV,
)


# ------------------------------------------------------------------ frecuencia
def freq_to_channel(freq_mhz: float) -> Tuple[int, int]:
    """f_RF = (422.4 + CH_NO/10) * (1 + HFREQ_PLL) MHz  ->  (CH_NO, HFREQ_PLL)."""
    hfreq = 1 if freq_mhz >= HFREQ_MIN_MHZ else 0
    ch = round((freq_mhz / (1 + hfreq) - FREQ_BASE_MHZ) / CH_STEP_MHZ)
    if not 0 <= ch <= CH_MAX:
        raise ValueError(f"{freq_mhz} MHz fuera de rango")
    return ch, hfreq


def channel_to_freq(ch: int, hfreq: int) -> float:
    return round((FREQ_BASE_MHZ + ch * CH_STEP_MHZ) * (1 + hfreq), 3)


# --------------------------------------------------------------- configuracion
@dataclass
class Config:
    freq_mhz: float = 915.0
    pa_power: int = PA_P10DBM
    rx_reduced_power: bool = False       # RX_RED_PWR: -1.6 mA, sensibilidad -1.5 dB
    auto_retran: bool = False            # AUTO_RETRAN
    rx_addr_width: int = 4               # 1 o 4
    tx_addr_width: int = 4               # 1 o 4
    rx_payload_len: int = MAX_PAYLOAD    # 1..32
    tx_payload_len: int = MAX_PAYLOAD    # 1..32
    rx_address: bytes = b"\xE7\xE7\xE7\xE7"
    crc: int = 16                        # 0 (off), 8 o 16
    xtal_mhz: int = 16                   # 4, 8, 12, 16, 20
    clk_out_mhz: Optional[float] = None  # None (off), 4, 2, 1, 0.5

    def validate(self) -> None:
        if self.rx_addr_width not in ADDR_WIDTH or self.tx_addr_width not in ADDR_WIDTH:
            raise ValueError("addr_width debe ser 1 o 4")
        if len(self.rx_address) != self.rx_addr_width:
            raise ValueError("len(rx_address) != rx_addr_width")
        if not (1 <= self.rx_payload_len <= MAX_PAYLOAD
                and 1 <= self.tx_payload_len <= MAX_PAYLOAD):
            raise ValueError(f"payload_len debe estar en 1..{MAX_PAYLOAD}")
        if self.pa_power not in (0, 1, 2, 3):
            raise ValueError("pa_power invalido")
        if self.crc not in (0, 8, 16):
            raise ValueError("crc debe ser 0, 8 o 16")
        if self.xtal_mhz not in XOF:
            raise ValueError("xtal_mhz debe ser 4, 8, 12, 16 o 20")
        if self.clk_out_mhz is not None and self.clk_out_mhz not in CLK_OUT:
            raise ValueError("clk_out_mhz debe ser None, 4, 2, 1 o 0.5")

    def to_bytes(self) -> bytes:
        """Serializa a los 10 bytes de configuracion (byte 0 primero)."""
        self.validate()
        ch, hf = freq_to_channel(self.freq_mhz)
        addr = bytes(self.rx_address).ljust(4, b"\x00")
        b = bytearray(CONFIG_LEN)
        b[0] = ch & 0xFF
        b[1] = ((self.auto_retran << 5) | (self.rx_reduced_power << 4)
                | (self.pa_power << 2) | (hf << 1) | (ch >> 8))
        b[2] = (ADDR_WIDTH[self.tx_addr_width] << 4) | ADDR_WIDTH[self.rx_addr_width]
        b[3] = self.rx_payload_len & 0x3F
        b[4] = self.tx_payload_len & 0x3F
        b[5:9] = addr
        crc_en = self.crc != 0
        crc16 = self.crc == 16
        up_en = self.clk_out_mhz is not None
        up_f = CLK_OUT[self.clk_out_mhz] if up_en else 0b11
        b[9] = ((crc16 << 7) | (crc_en << 6) | (XOF[self.xtal_mhz] << 3)
                | (up_en << 2) | up_f)
        return bytes(b)

    @classmethod
    def from_bytes(cls, raw: bytes) -> "Config":
        """Reconstruye una Config a partir de los 10 bytes leidos del chip."""
        if len(raw) != CONFIG_LEN:
            raise ValueError(f"se esperan {CONFIG_LEN} bytes")
        ch = ((raw[1] & 1) << 8) | raw[0]
        hf = (raw[1] >> 1) & 1
        txw = ADDR_WIDTH_INV.get((raw[2] >> 4) & 7, 4)
        rxw = ADDR_WIDTH_INV.get(raw[2] & 7, 4)
        crc = (16 if raw[9] & 0x80 else 8) if raw[9] & 0x40 else 0
        up_en = bool(raw[9] & 0x04)
        return cls(
            freq_mhz=channel_to_freq(ch, hf),
            pa_power=(raw[1] >> 2) & 3,
            rx_reduced_power=bool(raw[1] & 0x10),
            auto_retran=bool(raw[1] & 0x20),
            rx_addr_width=rxw,
            tx_addr_width=txw,
            rx_payload_len=raw[3] & 0x3F,
            tx_payload_len=raw[4] & 0x3F,
            rx_address=bytes(raw[5:5 + rxw]),
            crc=crc,
            xtal_mhz=XOF_INV.get((raw[9] >> 3) & 7, 0),
            clk_out_mhz=CLK_OUT_INV[raw[9] & 3] if up_en else None,
        )
