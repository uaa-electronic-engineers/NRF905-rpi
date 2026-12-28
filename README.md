# nrf905-rf-driver 

Driver en Python para el transceptor RF **nRF905** (433/868/915 MHz) sobre **Raspberry Pi 4 Model B**, usando SPI y GPIO.

Permite configurar el módulo (frecuencia, potencia, CRC, direcciones, longitud de payload), leer y escribir sus registros, y transmitir y recibir datos con llamadas simples. Por defecto opera a **915 MHz** con cristal de **16 MHz**.

```python
from nrf905 import NRF905, Config

with NRF905(Config(rx_payload_len=16, tx_payload_len=16)) as radio:
    radio.send(b"hola", address=b"\xE7\xE7\xE7\xE7")   # transmitir
    print(radio.receive(timeout=2))                    # recibir
```

Validación del driver en Python ejecutándose sobre una PCB del transceptor **RF905** diseñada y soldada por nosotros para la materia de **Sistemas de Comunicación**:

https://github.com/user-attachments/assets/9a67ae35-c6f4-4505-bca8-d026af5c612e

Demonstracion de transmision con la libreria de python.

## Características

- Configuración de alto nivel con `Config`: se convierte automáticamente a los 10 bytes de registros del chip y se **verifica leyendo de vuelta**.
- Acceso completo por SPI: configuración, dirección de transmisión y payload de TX/RX.
- Transmisión y recepción bloqueantes (`send`, `receive`, `listen`), con timeout.
- Cambio de frecuencia y potencia en ejecución.
- Paquete instalable con `pip` (estructura `src/`, `pyproject.toml`).
- La lógica de configuración no depende del hardware: se puede probar en cualquier PC.

## Hardware

| nRF905 | Raspberry Pi 4B (BCM) | Función |
|---|---|---|
| VCC | 3V3 (pin 1) | Alimentación, **3.3 V** |
| GND | GND | Tierra |
| CSN | GPIO8 / CE0 | Selección de chip SPI |
| SCK | GPIO11 | Reloj SPI |
| MOSI | GPIO10 | Datos hacia el módulo |
| MISO | GPIO9 | Datos desde el módulo |
| PWR | GPIO17 | `PWR_UP` |
| CE | GPIO27 | `TRX_CE` |
| TXEN | GPIO22 | `TX_EN` |
| DR | GPIO24 | Data Ready |
| AM | GPIO23 (opcional) | Address Match |
| CD | GPIO25 (opcional) | Carrier Detect |

Los pines de control se pueden cambiar en el constructor de `NRF905`.

Notas:
- El módulo funciona a 3.3 V. **No conectar a 5 V.**
- Para 915 MHz se necesita un módulo de la variante 868/915 MHz.
- El cristal declarado en `Config.xtal_mhz` debe coincidir con el del módulo (16 MHz por defecto).

## Requisitos

- Raspberry Pi 4 Model B con Raspberry Pi OS y Python 3.8 o superior.
- SPI habilitado:
  ```bash
  sudo raspi-config nonint do_spi 0
  ls /dev/spidev0.*        # debe listar spidev0.0 y spidev0.1
  ```
- Usuario en los grupos `spi` y `gpio` (por defecto en Raspberry Pi OS).

## Instalación

```bash
sudo apt update
sudo apt install -y git python3-venv python3-dev build-essential

git clone <URL-del-repositorio> NRF905-rpi
cd NRF905-rpi

python3 -m venv .venv
source .venv/bin/activate

python3 -m pip install -e .
```

Las dependencias (`spidev`, `RPi.GPIO`) se instalan automáticamente. Comprobación:

```bash
python3 -c "import spidev, RPi.GPIO, nrf905; print(nrf905.__version__)"
```

## Uso

### Configuración

Todo se define en `Config` al crear el objeto; la dirección de destino se pasa a `send()`.

```python
from nrf905 import NRF905, Config, PA_P6DBM

cfg = Config(
    freq_mhz=920.0,                    # frecuencia
    pa_power=PA_P6DBM,                 # potencia: +6 dBm
    rx_address=b"\xA1\xB2\xC3\xD4",    # dirección propia (la que escucha este nodo)
    rx_payload_len=16,
    tx_payload_len=16,
)

with NRF905(cfg) as radio:
    radio.send(b"hola", address=b"\x11\x22\x33\x44")   # dirección del nodo destino
    print(radio.receive(timeout=2))
```

Cambios en ejecución:

```python
radio.set_frequency(915.0)
radio.set_power(PA_M2DBM)

radio.config.rx_address = b"\x01\x02\x03\x04"
radio.write_config()                 # reescribe y verifica los registros
print(radio.read_config())           # configuración real del chip
```

### Parámetros de `Config`

| Campo | Defecto | Descripción |
|---|---|---|
| `freq_mhz` | `915.0` | Frecuencia de portadora (422.4–473.5 MHz y 844.8–947.0 MHz) |
| `pa_power` | `PA_P10DBM` | `PA_M10DBM`, `PA_M2DBM`, `PA_P6DBM`, `PA_P10DBM` |
| `rx_reduced_power` | `False` | Recepción de consumo reducido |
| `auto_retran` | `False` | Retransmisión automática |
| `rx_addr_width`, `tx_addr_width` | `4` | Ancho de dirección: 1 o 4 bytes |
| `rx_payload_len`, `tx_payload_len` | `32` | Longitud del payload: 1–32 bytes (fija) |
| `rx_address` | `E7E7E7E7` | Dirección propia |
| `crc` | `16` | CRC: 0, 8 o 16 bits |
| `xtal_mhz` | `16` | Cristal del módulo: 4, 8, 12, 16 o 20 MHz |
| `clk_out_mhz` | `None` | Reloj de salida: `None`, 4, 2, 1 o 0.5 MHz |

### Métodos de `NRF905`

| Grupo | Métodos |
|---|---|
| Configuración | `write_config`, `read_config`, `read_config_raw`, `write_config_bytes`, `set_frequency`, `set_power` |
| Dirección y payload | `write_tx_address`, `read_tx_address`, `write_tx_payload`, `read_tx_payload`, `read_rx_payload` |
| Modos | `power_down`, `standby`, `start_rx`, `stop_rx` |
| Transferencia | `send`, `retransmit`, `receive`, `listen` |
| Estado | `data_ready`, `address_match`, `carrier_detect` |
| Ciclo de vida | `close`, uso con `with` |

## Ejemplos

Enlace entre dos nodos (una Raspberry Pi con módulo cada uno):

```bash
# Nodo receptor
python3 Examples/rx_demo.py

# Nodo transmisor
python3 Examples/tx_demo.py
```

Para que el enlace funcione:
- Misma frecuencia, mismo `payload_len`, mismo CRC y mismo cristal en ambos nodos.
- La dirección de destino del transmisor debe ser igual al `rx_address` del receptor (mismos bytes, mismo orden).

Salida esperada: el transmisor imprime `TX #n: OK` y el receptor `RX #n: 'hola N'`.

## Estructura del proyecto

```
NRF905-rpi/
├── pyproject.toml
├── Examples/
│   ├── tx_demo.py
│   └── rx_demo.py
└── src/nrf905/
    ├── __init__.py      # API pública
    ├── constants.py     # comandos SPI, potencias, límites y tablas de bits
    ├── config.py        # Config y cálculo de frecuencia
    └── driver.py        # clase NRF905 (GPIO + SPI)
```

## Cómo funciona

- **Frecuencia:** `f = (422.4 + CH_NO/10) · (1 + HFREQ_PLL)` MHz. Para 915 MHz, `HFREQ_PLL=1` y `CH_NO=351`.
- **Configuración:** el chip guarda 10 bytes de registros. Con los valores por defecto (915 MHz, 16 MHz, +10 dBm, CRC16) son `5F 0F 44 20 20 E7 E7 E7 E7 DB`.
- **Modos:** el estado de los pines `PWR`, `CE` y `TXEN` fija el modo (apagado, standby, RX o TX). Todo acceso SPI se hace en standby.
- **Transmitir:** `send()` carga dirección y payload, activa `TXEN` y `CE`, y espera a que `DR` indique el fin de la transmisión.
- **Recibir:** `receive()` activa `CE` con `TXEN=0` y espera `DR` (dirección y CRC válidos); luego pasa a standby y lee el payload por SPI.

## Limitaciones

- `send()` devuelve `True` cuando el chip termina de transmitir; el nRF905 **no confirma la entrega**.
- El payload tiene longitud fija (no hay campo de longitud) y se rellena con ceros.
- Entre dos llamadas a `receive()` el módulo queda en standby y puede perder paquetes.
- La espera de `DR` es por sondeo (no usa interrupciones).

## Estado

- [x] Escritura y lectura de configuración por SPI
- [x] Transmisión (TX) en hardware real
- [ ] Enlace TX–RX validado entre dos nodos (alcance y tasa de error)

## Equipo

- Roberto <!-- TODO: agregar apellidos -->
- Sara Fernandez Muñoz
- Angel Daniel Hernandez Granados
