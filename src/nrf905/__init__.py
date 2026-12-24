"""Driver Python para el transceptor RF nRF905 (Raspberry Pi, SPI + GPIO)."""

from .config import Config, channel_to_freq, freq_to_channel
from .constants import PA_M2DBM, PA_M10DBM, PA_P6DBM, PA_P10DBM
from .driver import NRF905

__version__ = "0.1.0"

__all__ = [
    "NRF905",
    "Config",
    "PA_M10DBM",
    "PA_M2DBM",
    "PA_P6DBM",
    "PA_P10DBM",
    "channel_to_freq",
    "freq_to_channel",
]
