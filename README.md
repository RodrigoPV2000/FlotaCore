# FlotaCore — Sistema de gestión de flotas

**Versión prototipo R1 · Octubre 2026**  
Proyecto académico para administrar vehículos, conductores, viajes y mantenimientos de una flota terrestre.

**Arquitectura:** Python/Tkinter (interfaz) → `ctypes` (puente) → API C (`bridge/`) → clases C++17 (`engine/`) → archivos de texto (`data/`).

## Qué puede hacer

- Registrar camiones, autobuses y utilitarios, con placas únicas.
- Registrar conductores y verificar disponibilidad.
- Asignar viajes con origen y destino, sin permitir vehículos en otro viaje, en mantenimiento o conductores ocupados.
- Finalizar viajes, actualizar kilómetros y liberar conductor y vehículo.
- Registrar servicios y costos de mantenimiento; marcar una unidad temporalmente en mantenimiento/disponible.
- Consultar reportes de costos, alerta preventiva cada 10,000 km desde el último servicio y consumo estimado de combustible por viaje y por cada 100 km.
- Guardar y recuperar todo mediante `vehiculos.dat`, `conductores.dat`, `viajes.dat`, `mantenimientos.dat`. La primera ejecución inicia vacía.
- Rechazar datos inconsistentes; registrar líneas corruptas en `data/errores_carga.log`. Conservar `.bak` al reemplazar archivos existentes.

No incluye GPS, mapas, usuarios, bases de datos SQL, facturación ni acceso por Internet.

## Ejecución en Windows (paso a paso)

1. **Descomprime el ZIP completo**, por ejemplo en `Escritorio\\FlotaCore`. No ejecutes archivos dentro del ZIP sin extraer.
2. Instala **Python 3.10 o superior** desde python.org (con Tkinter, que suele venir incluido) y comprueba en `cmd` con `py -3 --version`.
3. Instala un compilador **g++ con soporte C++17** para Windows. Recomendado: MSYS2, entorno `UCRT64` con paquete `mingw-w64-ucrt-x86_64-gcc`, y agrega `C:\\msys64\\ucrt64\\bin` a `PATH`. Comprueba `g++ --version` desde CMD. Procura usar Python y g++ ambos de 64 bits.
4. Abre la carpeta `FlotaCore`, entra a `scripts` y haz doble clic en **`compilar_windows.bat`**. Generará `flota.dll` en la carpeta principal.
5. Después haz doble clic en **`ejecutar_windows.bat`**. Se abrirá la interfaz gráfica de FlotaCore. También puedes ejecutar `py -3 frontend\\app.py` desde la carpeta principal.
6. Registra un vehículo, registra un conductor, asigna un viaje, finalízalo, revisa reportes y pulsa **Guardar datos**. Cierra y abre: tus registros seguirán ahí.

**Si aparece «g++ no está instalado»:** instala MSYS2/MinGW-w64 y verifica que el comando `g++ --version` funciona en la misma terminal donde compilas.

**Si aparece «No se encuentra flota.dll»:** ejecuta `compilar_windows.bat` primero. **Si falla al cargar la DLL:** revisa que Python sea 64 bits y que `g++` esté correctamente instalado. No basta con instalar Visual Studio Code: VS Code es un editor, no el compilador.

**No necesitas instalar paquetes de `pip`.** Usa `tkinter`, `ctypes` y módulos estándar de Python.

## Ejecución en Linux

Requiere `g++`, `python3` con Tkinter y un escritorio gráfico. En Ubuntu/Debian, Tkinter se instala mediante `sudo apt install python3-tk` si hace falta.

```bash
cd FlotaCore
bash scripts/compilar_linux.sh
python3 frontend/app.py
```

O en un paso: `bash scripts/ejecutar_linux.sh`. El archivo nativo se llama `libflota.so`.

## Ejecución en macOS

Usa `bash scripts/compilar_linux.sh` (el script detecta macOS y genera `libflota.dylib`) y ejecuta `python3 frontend/app.py`. Necesitas las herramientas de compilación de Apple y Python con Tkinter. En macOS no se produce `.so`, sino `.dylib`.

## Pruebas

Linux/macOS, desde la carpeta `FlotaCore`:

```bash
g++ -std=c++17 -Wall -Wextra tests/pruebas_engine.cpp engine/flota.cpp engine/repositorio.cpp -o pruebas_engine
./pruebas_engine
python3 tests/pruebas_integracion.py
```

En Windows, compila `pruebas_engine.cpp` con g++ y ejecútalo desde CMD. Después de crear `flota.dll`, ejecuta `py -3 tests\\pruebas_integracion.py`.

Se han probado el motor C++, la API, el guardado, la recarga, las reglas para viajes y las advertencias por archivos corruptos. La prueba visual de la ventana depende de disponer de un entorno gráfico.

## Estructura del proyecto

```text
FlotaCore/
├── engine/
│   ├── flota.hpp           Clases, herencia, interfaces, fachada
│   ├── flota.cpp           Reglas y lógica C++
│   └── repositorio.cpp     Lectura y escritura de datos
├── bridge/
│   ├── flota_api.h         Contrato de API C
│   └── flota_api.cpp       Puente C plano exportado
├── frontend/
│   ├── motor_flota.py      Wrapper ctypes
│   └── app.py             Ventanas Tkinter
├── data/                  Persistencia local (se crea al guardar)
├── tests/
│   ├── pruebas_engine.cpp
│   └── pruebas_integracion.py
├── scripts/
│   ├── compilar_windows.bat
│   ├── ejecutar_windows.bat
│   ├── compilar_linux.sh
│   └── ejecutar_linux.sh
├── CMakeLists.txt
└── README.md
```

## Comunicación Python/C++

La interfaz de Python llama métodos de `MotorFlotaPy`; éstos invocan funciones `flota_*` de `flota.dll`/`libflota.so` usando `ctypes`. Las funciones exportadas convierten parámetros C simples (enteros, `double`, `char*`) en llamadas sobre `MotorFlota` C++ y devuelven IDs o códigos de estado. Nadie pasa objetos C++ a Python directamente. Los listados se entregan en buffers UTF-8 con campos separados por `|`.

**Códigos:** `-1` entrada inválida, `-2` no encontrado, `-3` regla de negocio violada, `-4` problema de archivo, `-5` buffer insuficiente, `-99` error interno. El texto del último error se consulta con `flota_ultimo_error()`.

## Tarifas y fórmulas del prototipo

| Tipo | Tarifa por km | Litros / 100 km |
|---|---:|---:|
| Camión | $2.50 MXN | 32 |
| Autobús | $3.20 MXN | 28 |
| Utilitario | $1.40 MXN | 11 |

- Costo de mantenimiento calculado: **kilometraje acumulado × tarifa + suma de servicios registrados**.
- Para camiones se agrega un **cargo ilustrativo de $100 MXN por eje**. Esta cantidad es una decisión de implementación, no está fijada en el anteproyecto; se puede ajustar en `Camion::costoMantenimiento()`.
- La estimación de consumo para un recorrido es `km × (litros por 100 km) / 100`. No es medición real.
- Se recomienda mantenimiento cuando `km actual - km al último mantenimiento >= 10000`.
- Las cantidades y tarifas son valores **académicos, no cotizaciones reales**.

## Limitaciones técnicas

Este prototipo **es monousuario y local**. El guardado escribe cada archivo de modo seguro con temporal y respaldo anterior, pero los cuatro archivos no forman una transacción atómica única; no se recomienda compartirlos entre múltiples instancias de la app. El formato `|` se sanea reemplazando el separador o saltos de línea en textos del usuario. La app no impone calendario real ni rastrea posición. El estado `EN_MANTENIMIENTO` se controla con los botones de Reportes. Se espera probar el paquete de Windows en una computadora Windows real antes de la entrega.

## Correspondencia con los integrantes del anteproyecto

- **Zaul:** `engine/flota.hpp`, `engine/flota.cpp`, C++ y pruebas del motor.
- **Juan:** `frontend/app.py`, diseño de ventanas y formularios.
- **Jilberto:** `engine/repositorio.cpp`, `bridge/`, `frontend/motor_flota.py` y scripts de compilación.

Todo el código se entrega en un solo repositorio, pero conviene que cada integrante pueda explicar y probar su componente. Las fechas del anteproyecto deben verificarse con el profesor.
