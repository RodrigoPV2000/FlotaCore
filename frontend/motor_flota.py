"""Capa Python que llama exclusivamente a funciones C de la biblioteca compilada."""
import ctypes as C
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
if sys.platform.startswith("win"):
    NOMBRE_BIBLIOTECA = "flota.dll"
elif sys.platform == "darwin":
    NOMBRE_BIBLIOTECA = "libflota.dylib"
else:
    NOMBRE_BIBLIOTECA = "libflota.so"

class ErrorMotor(Exception):
    def __init__(self, codigo, detalle):
        super().__init__(f"[{codigo}] {detalle}")
        self.codigo = codigo


def _parametros(lib, nombre, parametros, resultado=C.c_int):
    f = getattr(lib, nombre)
    f.argtypes = parametros
    f.restype = resultado
    return f


def codificar(valor):
    return str(valor).encode("utf-8")


class MotorFlotaPy:
    def __init__(self, directorio_datos=None, ruta_biblioteca=None):
        ruta = Path(ruta_biblioteca) if ruta_biblioteca else RAIZ / NOMBRE_BIBLIOTECA
        if not ruta.exists():
            raise FileNotFoundError(f"No se encuentra {ruta}. Primero debes compilar el motor C++.")
        self.lib = C.CDLL(str(ruta))
        h = C.c_void_p
        s = C.c_char_p
        n = C.c_int
        d = C.c_double
        b = C.POINTER(C.c_char)
        _parametros(self.lib, "flota_crear", [], h)
        _parametros(self.lib, "flota_destruir", [h], None)
        _parametros(self.lib, "flota_iniciar", [h, s])
        _parametros(self.lib, "flota_guardar", [h])
        _parametros(self.lib, "flota_registrar_vehiculo", [h, n, s, s, s, d, d])
        _parametros(self.lib, "flota_registrar_conductor", [h, s, s])
        _parametros(self.lib, "flota_asignar_viaje", [h, n, n, s, s])
        _parametros(self.lib, "flota_finalizar_viaje", [h, n, d])
        _parametros(self.lib, "flota_registrar_mantenimiento", [h, n, s, s, d])
        _parametros(self.lib, "flota_cambiar_estado_vehiculo", [h, n, n])
        for nombre in ("flota_listar_vehiculos", "flota_listar_conductores", "flota_listar_viajes", "flota_listar_mantenimientos"):
            _parametros(self.lib, nombre, [h, b, n])
        _parametros(self.lib, "flota_reporte_vehiculo", [h, n, b, n])
        _parametros(self.lib, "flota_costo_total", [h], d)
        _parametros(self.lib, "flota_consumo_viaje", [h, n], d)
        _parametros(self.lib, "flota_ultimo_error", [h, b, n])
        self._h = self.lib.flota_crear()
        if not self._h:
            raise ErrorMotor(-99, "El motor C++ no pudo inicializarse.")
        datos = Path(directorio_datos) if directorio_datos else RAIZ / "data"
        try:
            self.advertencia_carga = self._llamar("flota_iniciar", codificar(datos), permite_advertencia=True)
        except Exception:
            self.cerrar()
            raise

    def _mensaje_error(self):
        buf = C.create_string_buffer(4096)
        self.lib.flota_ultimo_error(self._h, buf, len(buf))
        return buf.value.decode("utf-8", errors="replace") or "Error desconocido del motor C++."

    def _llamar(self, nombre, *args, permite_advertencia=False):
        codigo = getattr(self.lib, nombre)(self._h, *args)
        if codigo < 0:
            raise ErrorMotor(codigo, self._mensaje_error())
        return codigo

    def _listar(self, funcion, *args):
        # La API señala -5 para un buffer pequeño. El tamaño crece si hace falta.
        tam = 65536
        while tam <= 8 * 1024 * 1024:
            buf = C.create_string_buffer(tam)
            resultado = getattr(self.lib, funcion)(self._h, *args, buf, len(buf))
            if resultado == -5:
                tam *= 2
                continue
            if resultado < 0:
                raise ErrorMotor(resultado, self._mensaje_error())
            salida = buf.value.decode("utf-8")
            return [linea.split("|") for linea in salida.splitlines() if linea]
        raise ErrorMotor(-5, "Demasiados resultados para mostrar en una sola consulta.")

    def registrar_vehiculo(self, tipo, placa, marca, modelo, extra1, extra2):
        return self._llamar("flota_registrar_vehiculo", int(tipo), codificar(placa), codificar(marca), codificar(modelo), float(extra1), float(extra2))

    def registrar_conductor(self, nombre, licencia):
        return self._llamar("flota_registrar_conductor", codificar(nombre), codificar(licencia))

    def asignar_viaje(self, vehiculo_id, conductor_id, origen, destino):
        return self._llamar("flota_asignar_viaje", int(vehiculo_id), int(conductor_id), codificar(origen), codificar(destino))

    def finalizar_viaje(self, viaje_id, km):
        return self._llamar("flota_finalizar_viaje", int(viaje_id), float(km))

    def registrar_mantenimiento(self, vehiculo_id, fecha, descripcion, costo):
        return self._llamar("flota_registrar_mantenimiento", int(vehiculo_id), codificar(fecha), codificar(descripcion), float(costo))

    def cambiar_estado_vehiculo(self, vehiculo_id, en_mantenimiento):
        return self._llamar("flota_cambiar_estado_vehiculo", int(vehiculo_id), int(bool(en_mantenimiento)))

    def listar_vehiculos(self):
        return self._listar("flota_listar_vehiculos")

    def listar_conductores(self):
        return self._listar("flota_listar_conductores")

    def listar_viajes(self):
        return self._listar("flota_listar_viajes")

    def listar_mantenimientos(self):
        return self._listar("flota_listar_mantenimientos")

    def reporte_vehiculo(self, vehiculo_id):
        resultado = self._listar("flota_reporte_vehiculo", int(vehiculo_id))
        return resultado[0] if resultado else []

    def consumo_viaje(self, viaje_id):
        valor = self.lib.flota_consumo_viaje(self._h, int(viaje_id))
        if valor < 0:
            raise ErrorMotor(-2, self._mensaje_error())
        return valor

    def costo_total(self):
        valor = self.lib.flota_costo_total(self._h)
        if valor < 0:
            raise ErrorMotor(-99, self._mensaje_error())
        return valor

    def guardar(self):
        return self._llamar("flota_guardar")

    def cerrar(self):
        if getattr(self, "_h", None):
            self.lib.flota_destruir(self._h)
            self._h = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.cerrar()
