#!/usr/bin/env python3
"""Nodo transmisor de ejemplo: envía "hola N" cada segundo.

Los parámetros de radio (frecuencia, payload) deben coincidir con rx_ejemplo.py.
DIR_DESTINO debe ser igual a DIR_PROPIA del receptor.

Uso:  python3 tx_ejemplo.py        (Ctrl+C para salir)
"""
import time

from nrf905 import NRF905, Config, PA_P10DBM

# ------------------------------------------------------------ parámetros
FREQ_MHZ = 915.0
POTENCIA = PA_P10DBM                     # PA_M10DBM, PA_M2DBM, PA_P6DBM, PA_P10DBM
PAYLOAD_LEN = 16                         # bytes (1..32), igual en ambos nodos
DIR_PROPIA = b"\xA1\xA2\xA3\xA4"         # rx_address de este nodo (no se usa para TX)
DIR_DESTINO = b"\xE7\xE7\xE7\xE7"        # = DIR_PROPIA de rx_ejemplo.py
INTERVALO_S = 1.0

cfg = Config(
    freq_mhz=FREQ_MHZ,
    pa_power=POTENCIA,
    rx_address=DIR_PROPIA,
    rx_payload_len=PAYLOAD_LEN,
    tx_payload_len=PAYLOAD_LEN,
    crc=16,
    xtal_mhz=16,
)


def main():
    with NRF905(cfg) as radio:
        print("Config en el chip:", radio.read_config())
        radio.write_tx_address(DIR_DESTINO)      # se conserva entre envíos
        n = 0
        try:
            while True:
                ok = radio.send(f"hola {n}".encode())
                print(f"TX #{n}: {'OK' if ok else 'timeout'}")
                n += 1
                time.sleep(INTERVALO_S)
        except KeyboardInterrupt:
            print("\nTransmisión detenida.")


if __name__ == "__main__":
    main()
