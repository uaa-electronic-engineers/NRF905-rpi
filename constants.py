"""Constantes del nRF905: comandos SPI, niveles de potencia y tablas de bits."""

# ---------------------------------------------------------------- comandos SPI
W_CONFIG = 0x00          # 0000 AAAA, AAAA = byte inicial (0..9)
R_CONFIG = 0x10          # 0001 AAAA
W_TX_PAYLOAD = 0x20
R_TX_PAYLOAD = 0x21
W_TX_ADDRESS = 0x22
R_TX_ADDRESS = 0x23
R_RX_PAYLOAD = 0x24
CHANNEL_CONFIG = 0x80    # 1000 PPHC CCCCCCCC (PP=PA_PWR, H=HFREQ_PLL, C=CH_NO[8])

# ------------------------------------------------------------ potencia (PA_PWR)
PA_M10DBM = 0b00         # -10 dBm
PA_M2DBM = 0b01          #  -2 dBm
PA_P6DBM = 0b10          #  +6 dBm
PA_P10DBM = 0b11         # +10 dBm

# ----------------------------------------------------------- limites / formulas
CONFIG_LEN = 10          # bytes de configuracion
MAX_PAYLOAD = 32         # bytes
FREQ_BASE_MHZ = 422.4    # f_RF = (422.4 + CH_NO/10) * (1 + HFREQ_PLL)
CH_STEP_MHZ = 0.1
CH_MAX = 511             # CH_NO es de 9 bits
HFREQ_MIN_MHZ = 844.8    # >= 844.8 MHz -> HFREQ_PLL = 1 (868/915 MHz)

# ------------------------------------------------------------ tablas de bits
# XOF[2:0]: frecuencia del cristal (MHz) -> bits
XOF = {4: 0b000, 8: 0b001, 12: 0b010, 16: 0b011, 20: 0b100}
XOF_INV = {v: k for k, v in XOF.items()}

# UP_CLK_FREQ[1:0]: frecuencia del reloj de salida (MHz) -> bits
CLK_OUT = {4.0: 0b00, 2.0: 0b01, 1.0: 0b10, 0.5: 0b11}
CLK_OUT_INV = {v: k for k, v in CLK_OUT.items()}

# TX_AFW / RX_AFW: ancho de direccion (bytes) -> bits
ADDR_WIDTH = {1: 0b001, 4: 0b100}
ADDR_WIDTH_INV = {v: k for k, v in ADDR_WIDTH.items()}
