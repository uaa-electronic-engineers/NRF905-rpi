# SPi Constantes 
W_CONFIG = 0x00          
R_CONFIG = 0x10          
W_TX_PAYLOAD = 0x20
R_TX_PAYLOAD = 0x21
W_TX_ADDRESS = 0x22
R_TX_ADDRESS = 0x23
R_RX_PAYLOAD = 0x24
CHANNEL_CONFIG = 0x80    

# potencia  constatnes
PA_M10DBM = 0b00         
PA_M2DBM = 0b01          
PA_P6DBM = 0b10          
PA_P10DBM = 0b11         

#  limites y  formulas
CONFIG_LEN = 10          
MAX_PAYLOAD = 32         
FREQ_BASE_MHZ = 422.4    
CH_STEP_MHZ = 0.1
CH_MAX = 511             
HFREQ_MIN_MHZ = 844.8    

# Frecuencias y Direcciones
XOF = {4: 0b000, 8: 0b001, 12: 0b010, 16: 0b011, 20: 0b100}
XOF_INV = {v: k for k, v in XOF.items()}

# UP_CLK_FREQ[1:0]: frecuencia del reloj de salida (MHz) -> bits
CLK_OUT = {4.0: 0b00, 2.0: 0b01, 1.0: 0b10, 0.5: 0b11}
CLK_OUT_INV = {v: k for k, v in CLK_OUT.items()}

# TX_AFW / RX_AFW: ancho de direccion (bytes) -> bits
ADDR_WIDTH = {1: 0b001, 4: 0b100}
ADDR_WIDTH_INV = {v: k for k, v in ADDR_WIDTH.items()}
