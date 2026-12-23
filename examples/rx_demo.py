2#!/usr/bin/env python3
"""Nodo receptor de ejemplo: imprime los paquetes que llegan a DIR_PROPIA.

Los parámetros de radio (frecuencia, payload) deben coincidir con tx_ejemplo.py.
DIR_PROPIA debe ser igual a DIR_DESTINO del transmisor.

Uso:  python3 rx_ejemplo.py        (Ctrl+C para salir)
"""
from nrf905 import NRF905, Config, PA_P10DBM

# ------------------------------------------------------------ parámetros
FREQ_MHZ = 915.0
POTENCIA = PA_P10DBM
PAYLOAD_LEN = 16                         # bytes (1..32), igual en ambos nodos
DIR_PROPIA = b"\xE7\xE7\xE7\xE7"         # = DIR_DESTINO de tx_ejemplo.py
TIMEOUT_S = 5.0                          # aviso si no llega nada en este tiempo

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
        print(f"Escuchando en {FREQ_MHZ} MHz, dirección {DIR_PROPIA.hex()} ...")
        n = 0
        try:
            while True:
                pkt = radio.receive(timeout=TIMEOUT_S)
                if pkt is None:
                    print(f"(sin paquetes en {TIMEOUT_S:.0f} s)")
                    continue
                n += 1
                texto = pkt.rstrip(b"\x00").decode(errors="replace")
                print(f"RX #{n}: {texto!r}")
        except KeyboardInterrupt:
            print("\nRecepción detenida.")


if __name__ == "__main__":
    main()
