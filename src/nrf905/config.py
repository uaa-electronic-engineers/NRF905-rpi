"""Configuración, conversión de frecuencia y codificación de registros del NRF905."""

# Importa el decorador dataclass para representar opciones como datos estructurados.
from dataclasses import dataclass
# Importa tipos opcionales y tuplas utilizados en las firmas de las funciones.
from typing import Optional, Tuple

# Importa las constantes públicas y tablas inversas necesarias para configurar el chip.
from .constants import (
    # Mapeo entre anchos de dirección en bytes y sus códigos binarios.
    ADDR_WIDTH, ADDR_WIDTH_INV,
    # Límite y separación de canales, además de la frecuencia mínima de banda alta.
    CH_MAX, CH_STEP_MHZ,
    # Tabla de frecuencias de reloj de salida y su conversión inversa.
    CLK_OUT, CLK_OUT_INV,
    # Tamaño del bloque de configuración del chip.
    CONFIG_LEN,
    # Frecuencia base y frecuencia mínima que activa el multiplicador alto.
    FREQ_BASE_MHZ, HFREQ_MIN_MHZ,
    # Máximo tamaño de carga útil y nivel máximo de potencia por defecto.
    MAX_PAYLOAD, PA_P10DBM,
    # Tabla de valores admitidos para el cristal y su conversión inversa.
    XOF, XOF_INV,
)


# ------------------------------------------------------------------ frecuencia
# Convierte una frecuencia RF expresada en MHz a canal y bit de banda.
def freq_to_channel(freq_mhz: float) -> Tuple[int, int]:
    """Convierte MHz a (CH_NO, HFREQ_PLL) según f_RF = (422.4 + CH_NO/10) × (1 + HFREQ_PLL) MHz."""
    # Selecciona 1 para la banda alta y 0 para la banda baja.
    hfreq = 1 if freq_mhz >= HFREQ_MIN_MHZ else 0
    # Calcula el canal más cercano eliminando el factor de banda antes de redondear.
    ch = round((freq_mhz / (1 + hfreq) - FREQ_BASE_MHZ) / CH_STEP_MHZ)
    # Comprueba que el canal calculado pertenezca al rango admitido por el chip.
    if not 0 <= ch <= CH_MAX:
        # Informa qué frecuencia quedó fuera del rango válido.
        raise ValueError(f"{freq_mhz} MHz fuera de rango")
    # Devuelve el número de canal y el selector de banda alta.
    return ch, hfreq


# Convierte un número de canal y el selector de banda a la frecuencia real.
def channel_to_freq(ch: int, hfreq: int) -> float:
    # Aplica la fórmula RF, redondea a tres decimales y devuelve el resultado.
    return round((FREQ_BASE_MHZ + ch * CH_STEP_MHZ) * (1 + hfreq), 3)


# --------------------------------------------------------------- configuracion
# Agrupa todas las opciones de configuración del NRF905 en un único objeto.
@dataclass
class Config:
    # Indica la frecuencia RF que se desea transmitir o recibir.
    freq_mhz: float = 915.0
    # Define el nivel de potencia PA; por defecto usa el nivel de 10 dBm.
    pa_power: int = PA_P10DBM
    # Reduce la potencia y sensibilidad en recepción para ahorrar aproximadamente 1.6 mA.
    rx_reduced_power: bool = False
    # Activa o desactiva la retransmisión automática del transmisor.
    auto_retran: bool = False
    # Establece el ancho de dirección RX: 1 o 4 bytes.
    rx_addr_width: int = 4
    # Establece el ancho de dirección TX: 1 o 4 bytes.
    tx_addr_width: int = 4
    # Indica cuántos bytes se reciben por paquete, desde 1 hasta el máximo admitido.
    rx_payload_len: int = MAX_PAYLOAD
    # Indica cuántos bytes se transmiten por paquete, desde 1 hasta el máximo admitido.
    tx_payload_len: int = MAX_PAYLOAD
    # Contiene la dirección local de recepción usada por el chip.
    rx_address: bytes = b"\xE7\xE7\xE7\xE7"
    # Selecciona CRC desactivado, CRC de 8 bits o CRC de 16 bits.
    crc: int = 16
    # Indica la frecuencia del cristal conectado al NRF905.
    xtal_mhz: int = 16
    # Selecciona el reloj de salida; None desactiva esta señal.
    clk_out_mhz: Optional[float] = None

    # Valida que todos los campos tengan valores admitidos por el chip.
    def validate(self) -> None:
        # Comprueba que los dos anchos de dirección estén dentro del catálogo admitido.
        if self.rx_addr_width not in ADDR_WIDTH or self.tx_addr_width not in ADDR_WIDTH:
            # Rechaza cualquier ancho distinto de 1 o 4 bytes.
            raise ValueError("addr_width debe ser 1 o 4")
        # Comprueba que la dirección RX tenga exactamente el número de bytes declarado.
        if len(self.rx_address) != self.rx_addr_width:
            # Rechaza una dirección cuyo tamaño no coincide con rx_addr_width.
            raise ValueError("len(rx_address) != rx_addr_width")
        # Comprueba simultáneamente las longitudes de carga útil RX y TX.
        if not (1 <= self.rx_payload_len <= MAX_PAYLOAD
                and 1 <= self.tx_payload_len <= MAX_PAYLOAD):
            # Rechaza cualquier carga útil fuera del rango permitido.
            raise ValueError(f"payload_len debe estar en 1..{MAX_PAYLOAD}")
        # Comprueba que el nivel de potencia esté dentro de los cuatro códigos válidos.
        if self.pa_power not in (0, 1, 2, 3):
            # Informa que el valor seleccionado para PA no es válido.
            raise ValueError("pa_power invalido")
        # Comprueba que el modo CRC sea desactivado, 8 bits o 16 bits.
        if self.crc not in (0, 8, 16):
            # Rechaza modos CRC no admitidos por el registro del chip.
            raise ValueError("crc debe ser 0, 8 o 16")
        # Comprueba que la frecuencia del cristal exista en la tabla de valores admitidos.
        if self.xtal_mhz not in XOF:
            # Informa cuáles son las frecuencias de cristal válidas.
            raise ValueError("xtal_mhz debe ser 4, 8, 12, 16 o 20")
        # Permite reloj desactivado o exige una frecuencia de salida válida.
        if self.clk_out_mhz is not None and self.clk_out_mhz not in CLK_OUT:
            # Rechaza cualquier frecuencia de salida que el chip no pueda generar.
            raise ValueError("clk_out_mhz debe ser None, 4, 2, 1 o 0.5")

    # Serializa esta configuración en los diez bytes exigidos por el registro del chip.
    def to_bytes(self) -> bytes:
        """Serializa a los 10 bytes de configuración (byte 0 primero)."""
        # Ejecuta las validaciones antes de construir el bloque binario.
        self.validate()
        # Convierte la frecuencia configurada en canal y selector de banda.
        ch, hf = freq_to_channel(self.freq_mhz)
        # Completa la dirección hasta cuatro bytes y conserva solo bytes válidos.
        addr = bytes(self.rx_address).ljust(4, b"\x00")
        # Reserva exactamente diez bytes para la configuración.
        b = bytearray(CONFIG_LEN)
        # Guarda los ocho bits bajos del número de canal en el byte 0.
        b[0] = ch & 0xFF
        # Combina retransmisión, potencia RX, PA, banda alta y bit alto de canal.
        b[1] = ((self.auto_retran << 5) | (self.rx_reduced_power << 4)
                | (self.pa_power << 2) | (hf << 1) | (ch >> 8))
        # Combina los códigos de ancho de dirección TX y RX en el byte 2.
        b[2] = (ADDR_WIDTH[self.tx_addr_width] << 4) | ADDR_WIDTH[self.rx_addr_width]
        # Guarda la longitud RX limitada a seis bits en el byte 3.
        b[3] = self.rx_payload_len & 0x3F
        # Guarda la longitud TX limitada a seis bits en el byte 4.
        b[4] = self.tx_payload_len & 0x3F
        # Copia los cuatro bytes de dirección en los bytes 5 a 8.
        b[5:9] = addr
        # Determina si el CRC debe habilitarse.
        crc_en = self.crc != 0
        # Determina si se seleccionó CRC de 16 bits en vez de 8 bits.
        crc16 = self.crc == 16
        # Determina si la salida de reloj está habilitada.
        up_en = self.clk_out_mhz is not None
        # Obtiene el código de frecuencia de salida o usa 3 como apagado.
        up_f = CLK_OUT[self.clk_out_mhz] if up_en else 0b11
        # Combina CRC, cristal y salida de reloj en el byte de configuración final.
        b[9] = ((crc16 << 7) | (crc_en << 6) | (XOF[self.xtal_mhz] << 3)
                | (up_en << 2) | up_f)
        # Convierte el bytearray mutable en bytes finales y devuelve el registro.
        return bytes(b)

    # Construye una configuración desde los diez bytes leídos del chip.
    @classmethod
    def from_bytes(cls, raw: bytes) -> "Config":
        """Reconstruye una Config a partir de los 10 bytes leídos del chip."""
        # Comprueba que la respuesta tenga exactamente el tamaño esperado.
        if len(raw) != CONFIG_LEN:
            # Informa el tamaño correcto esperado por el decodificador.
            raise ValueError(f"se esperan {CONFIG_LEN} bytes")
        # Reconstruye los nueve bits del canal usando el bit alto del byte 1.
        ch = ((raw[1] & 1) << 8) | raw[0]
        # Extrae el bit que indica si se usa la banda de frecuencia alta.
        hf = (raw[1] >> 1) & 1
        # Decodifica el ancho TX; usa 4 bytes si el código almacenado no es conocido.
        txw = ADDR_WIDTH_INV.get((raw[2] >> 4) & 7, 4)
        # Decodifica el ancho RX; usa 4 bytes si el código almacenado no es conocido.
        rxw = ADDR_WIDTH_INV.get(raw[2] & 7, 4)
        # Decodifica primero CRC16, después CRC8 y finalmente CRC desactivado.
        crc = (16 if raw[9] & 0x80 else 8) if raw[9] & 0x40 else 0
        # Convierte el bit de salida de reloj en un indicador booleano.
        up_en = bool(raw[9] & 0x04)
        # Crea la instancia decodificando cada campo desde su posición de registro.
        return cls(
            # Reconstruye la frecuencia a partir del canal y la banda seleccionada.
            freq_mhz=channel_to_freq(ch, hf),
            # Extrae los dos bits de potencia PA desde el byte 1.
            pa_power=(raw[1] >> 2) & 3,
            # Convierte el bit de potencia reducida RX a booleano.
            rx_reduced_power=bool(raw[1] & 0x10),
            # Convierte el bit de retransmisión automática a booleano.
            auto_retran=bool(raw[1] & 0x20),
            # Asigna el ancho RX decodificado.
            rx_addr_width=rxw,
            # Asigna el ancho TX decodificado.
            tx_addr_width=txw,
            # Extrae la longitud RX de los seis bits inferiores del byte 3.
            rx_payload_len=raw[3] & 0x3F,
            # Extrae la longitud TX de los seis bits inferiores del byte 4.
            tx_payload_len=raw[4] & 0x3F,
            # Copia desde el registro los bytes correspondientes al ancho RX.
            rx_address=bytes(raw[5:5 + rxw]),
            # Asigna el modo de CRC decodificado.
            crc=crc,
            # Convierte el código de cristal al valor en MHz, usando 0 como desconocido.
            xtal_mhz=XOF_INV.get((raw[9] >> 3) & 7, 0),
            # Decodifica la frecuencia de salida solo si la salida está habilitada.
            clk_out_mhz=CLK_OUT_INV[raw[9] & 3] if up_en else None,
        )
