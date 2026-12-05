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
