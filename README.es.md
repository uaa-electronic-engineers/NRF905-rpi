# nrf905-rf-driver

> Una librería en Python que controla el transceptor sub-GHz Nordic nRF905 desde Linux embebido, y la placa de 915 MHz que diseñamos para usarlo con una Raspberry Pi 4.

![Render 3D de la placa nRF905](docs/images/board-render.png)

*Render 3D de la placa, hecho en KiCad.*

- **Librería:** driver SPI y GPIO a nivel de registros, que verifica cada configuración leyéndola de vuelta
- **Placa:** diseño de 2 capas en KiCad basado en el layout de referencia de Nordic para 915 MHz, fabricado y soldado a mano
- **RF:** red de acoplo de diferencial a 50 Ω, analizada con un modelo reproducible en Python

**Tecnologías:** Linux embebido · Python · SPI (`spidev`) · GPIO (`RPi.GPIO`) · KiCad 10 · RF a 915 MHz

[English version](README.md) · [Reporte técnico](docs/reporte_nrf905.pdf)

## Demo

https://github.com/user-attachments/assets/9a67ae35-c6f4-4505-bca8-d026af5c612e

*`tx_demo.py` en una Raspberry Pi 4 Model B conectada a nuestra placa. Cada `OK` indica que el nRF905 activó `DR`, la señal de que terminó de transmitir un paquete.*

## Por dónde empezar

| Si te interesa | Empieza aquí |
|---|---|
| Linux embebido | [`driver.py`](src/nrf905/driver.py), [notas del protocolo](docs/protocol-notes.md) (en inglés) |
| RF | [Acoplo de impedancias](docs/impedance-matching.md) (en inglés), [script de cálculo](docs/calculations/matching_network.py) |
| Layout de PCB o de circuitos integrados | [Diseño de la placa](#diseño-de-la-placa), [proyecto de KiCad](hardware/README.md) (en inglés) |

## Sistema

```mermaid
flowchart LR
    subgraph PI["Raspberry Pi 4 Model B"]
        DRV["Librería nrf905"]
        SPI["spidev"]
        GPIO["RPi.GPIO"]
        PWR["Alimentación de 3.3 V"]
        DRV --- SPI
        DRV --- GPIO
    end
    subgraph PCB["Placa nRF905"]
        J2["Conector J2"]
        U1["nRF905"]
        MN["Red de acoplo de 915 MHz"]
        J3["Conector SMA"]
        J2 <--> U1
        U1 <-->|"ANT1 / ANT2"| MN
        MN <--> J3
    end
    ANT["Antena de 915 MHz"]
    SPI <-->|"SPI: CSN, SCK, MOSI, MISO"| J2
    GPIO <-->|"Control: PWR_UP, TRX_CE, TX_EN<br/>Estado: DR, AM, CD"| J2
    PWR -->|"3.3 V, GND"| J2
    J3 <--> ANT
```

| Especificación | Valor de diseño |
|---|---|
| Frecuencia | 915 MHz (canal 351) |
| Modulación | GFSK, 50 kbps |
| Potencia de salida configurada | +10 dBm; también −10, −2 y +6 dBm |
| Payload | 1–32 bytes, longitud fija, CRC de 16 bits |
| SPI | Modo 0, 1 MHz |
| Placa | 35.4 × 23.4 mm, 2 capas, FR-4 de 1.6 mm |

Son valores de diseño, no mediciones.

## La librería

```python
from nrf905 import NRF905, Config

config = Config(freq_mhz=915.0, rx_payload_len=16, tx_payload_len=16)

with NRF905(config) as radio:
    radio.send(b"hola", address=b"\xE7\xE7\xE7\xE7")
    packet = radio.receive(timeout=2)    # None si no llega nada
```

- **Configuración legible, registros verificados.** `Config` valida cada campo y lo convierte en los 10 bytes de configuración del chip. El driver los lee de vuelta y lanza un error si no coinciden, lo que revela fallas de cableado, alimentación o SPI desde el arranque.
- **Se puede probar sin hardware.** `spidev` y `RPi.GPIO` se cargan solo al abrir un radio, así que la lógica de configuración funciona en cualquier computadora.
- **Cierre seguro.** Al salir del bloque `with`, el radio se apaga y se liberan SPI y GPIO.

Las [notas del protocolo](docs/protocol-notes.md) (en inglés) explican el mapa de registros, la ecuación de frecuencia, los comandos SPI y cada método.

<details>
<summary><strong>Referencia rápida de la API</strong></summary>

**Campos de `Config`**

| Campo | Por defecto | Valores aceptados |
|---|---|---|
| `freq_mhz` | `915.0` | 422.4–473.5 o 844.8–947.0 MHz |
| `pa_power` | `PA_P10DBM` | `PA_M10DBM`, `PA_M2DBM`, `PA_P6DBM`, `PA_P10DBM` |
| `rx_reduced_power` | `False` | Recepción con menor consumo y menor sensibilidad |
| `auto_retran` | `False` | Retransmisión automática |
| `rx_addr_width`, `tx_addr_width` | `4` | 1 o 4 bytes |
| `rx_payload_len`, `tx_payload_len` | `32` | 1–32 bytes |
| `rx_address` | `E7 E7 E7 E7` | Dirección propia, de `rx_addr_width` bytes |
| `crc` | `16` | 0 (desactivado), 8 o 16 bits |
| `xtal_mhz` | `16` | 4, 8, 12, 16 o 20 MHz; debe coincidir con el cristal montado |
| `clk_out_mhz` | `None` | `None` (desactivado), 4, 2, 1 o 0.5 MHz |

**Métodos de `NRF905`**

| Grupo | Métodos |
|---|---|
| Configuración | `write_config`, `read_config`, `read_config_raw`, `write_config_bytes`, `set_frequency`, `set_power` |
| Dirección y payload | `write_tx_address`, `read_tx_address`, `write_tx_payload`, `read_tx_payload`, `read_rx_payload` |
| Modos | `power_down`, `standby`, `start_rx`, `stop_rx` |
| Transferencia | `send`, `retransmit`, `receive`, `listen` |
| Estado | `data_ready`, `address_match`, `carrier_detect` |
| Cierre | `close`, automático con `with` |

</details>

### Inicio rápido

En una Raspberry Pi 4 con Raspberry Pi OS y Python 3.8 o posterior:

```bash
sudo raspi-config nonint do_spi 0
sudo apt update
sudo apt install -y git python3-venv python3-dev build-essential

git clone https://github.com/uaa-electronic-engineers/NRF905-rpi.git
cd NRF905-rpi
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -e .

python3 examples/tx_demo.py
```

Si tienes un segundo nodo, ejecuta en él `examples/rx_demo.py` para escuchar los paquetes. Ambos deben usar la misma frecuencia, longitud de payload, CRC y cristal, y la dirección de destino debe ser igual al `rx_address` del receptor.

Las pruebas de configuración y del driver simulado funcionan en cualquier computadora:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

### Conexiones

> [!WARNING]
> El nRF905 funciona a 3.3 V; no conectes ningún pin a 5 V. Conecta una antena de 915 MHz o una carga de 50 Ω antes de transmitir y consulta las normas de radio de tu país.

| Señal del nRF905 | Pin de J2 | GPIO (BCM) | Pin de la Pi | Dirección |
|---|---|---|---|---|
| VDD | 1 | — | 1 (3V3) | Pi → placa |
| GND | 13, 14 | — | 6 | — |
| CSN | 12 | GPIO8 / CE0 | 24 | Pi → nRF905 |
| SCK | 11 | GPIO11 | 23 | Pi → nRF905 |
| MOSI | 10 | GPIO10 | 19 | Pi → nRF905 |
| MISO | 9 | GPIO9 | 21 | nRF905 → Pi |
| PWR_UP | 4 | GPIO17 | 11 | Pi → nRF905 |
| TRX_CE | 3 | GPIO27 | 13 | Pi → nRF905 |
| TX_EN | 2 | GPIO22 | 15 | Pi → nRF905 |
| DR | 8 | GPIO24 | 18 | nRF905 → Pi |
| AM (opcional) | 7 | GPIO23 | 16 | nRF905 → Pi |
| CD (opcional) | 6 | GPIO25 | 22 | nRF905 → Pi |
| UPCLK | 5 | Sin conectar | — | nRF905 → conector |

## Diseño de la placa

| Capa superior | Capa inferior | Vista 3D |
|:---:|:---:|:---:|
| ![Cobre de la capa superior](docs/images/pcb-layout-top.png) | ![Cobre de la capa inferior](docs/images/pcb-layout-bottom.png) | ![Vista 3D de la placa](docs/images/pcb-3d.png) |

[Esquemático (PDF)](hardware/exports/schematic.pdf) · [Layout (PDF)](hardware/exports/pcb-layout.pdf) · [Lista de materiales](hardware/exports/bom.csv) · [Proyecto de KiCad](hardware/README.md)

Partimos del circuito y el layout de referencia de Nordic para 868/915 MHz con salida de un solo extremo (single-ended). Los adaptamos a un conector para la Raspberry Pi, un SMA de borde y los componentes que pudimos conseguir.

| Decisión | Motivo |
|---|---|
| Todas las señales en la capa superior y plano de GND en la inferior | Da a las señales de RF y digitales un camino de retorno continuo |
| Sin plano de cobre superior alrededor de la red de acoplo | Evita capacitancia parásita en los nodos ANT1 y ANT2 |
| Ramas ANT1 y ANT2 compactas y de longitud casi igual | Mantiene equilibrado el puerto diferencial |
| 50 vías de GND, seis de ellas bajo el chip | Reduce la inductancia a tierra y disipa calor |
| Capacitores de carga de 22 pF en el cristal | Presentan unos 12 pF, la carga que especifica el cristal |

## Acoplo de impedancias

El nRF905 necesita una carga diferencial de **225 + j210 Ω**, pero una antena es de 50 Ω y de un solo extremo. Siete componentes adaptan una a la otra. El análisis resuelve la red paso a paso y después la modela con las longitudes de pista de nuestra placa.

![Carga simulada en el puerto de antena al aumentar los parásitos del layout](docs/images/matching-impedance.png)

- Con componentes ideales, el chip ve 95 + j75 Ω, a unos 1.5 dB del óptimo.
- Al añadir una parte moderada de la inductancia estimada de pistas y vías, la carga queda a menos de 0.5 dB. Al añadirla toda, vuelve a alejarse.
- Por eso el layout forma parte de la red de acoplo, y conservamos tanto la disposición de Nordic como sus valores.

Estos resultados son simulados. El [análisis completo](docs/impedance-matching.md) (en inglés) incluye cada paso, los supuestos y la pista de salida.

## Estado

| Función | Estado | Evidencia |
|---|---|---|
| Codificación de la configuración | Probada | [`tests/test_config.py`](tests/test_config.py) |
| Configuración por SPI con verificación | Funciona en hardware | `tx_demo.py` verifica todos los registros antes de transmitir |
| Transmisión de paquetes | Funciona en hardware | Video de la demo |
| Recepción de paquetes | Implementada, probada con SPI y GPIO simulados | [`tests/test_driver.py`](tests/test_driver.py) |
| Enlace entre dos nodos, alcance y potencia de salida | Sin medir | — |

### Limitaciones conocidas

- `send()` confirma que el chip terminó de transmitir, no que otro nodo recibió el paquete. El nRF905 no tiene acuse de recibo.
- El payload tiene longitud fija y se rellena con ceros.
- El radio vuelve a standby entre llamadas a `receive()` y puede perder paquetes en ese intervalo.
- El driver consulta `DR` cada 0.2 ms en lugar de usar interrupciones GPIO.
- El pin 17 (VDD) no tiene un capacitor de desacoplo propio; el más cercano está a 6 mm.

### Próximos pasos

- Sustituir el sondeo de `DR` por eventos de flanco GPIO
- Comprobar la red de acoplo con una simulación electromagnética
- Añadir un capacitor de desacoplo junto al pin 17 en la próxima revisión de la placa

## Repositorio

```text
├── src/nrf905/            Librería en Python
├── examples/              Demos de transmisión y recepción
├── tests/                 Pruebas de configuración y del driver simulado
├── hardware/              Proyecto de KiCad y exportaciones
└── docs/                  Notas del protocolo, acoplo de impedancias, reporte
```

## Equipo

- **Driver en Python:** Sara Fernández Muñoz, Ángel Daniel Hernández Granados y Roberto López Rodríguez
- **Placa:** los tres anteriores, Rafael Odin Jiménez de Luna y Jonathan Anderson Rivera

Proyecto de la materia de Sistemas de Comunicación, Ingeniería en Electrónica, Universidad Autónoma de Aguascalientes.

## Licencia

Publicado bajo la [licencia MIT](LICENSE). Las librerías de componentes de terceros mantienen sus propios términos.
