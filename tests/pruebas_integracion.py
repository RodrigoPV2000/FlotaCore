"""Pruebas reales C++ -> API C -> ctypes -> Python y persistencia."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "frontend"))
from motor_flota import MotorFlotaPy, ErrorMotor


def rechaza(accion, codigo):
    try:
        accion()
    except ErrorMotor as error:
        assert error.codigo == codigo, error
        return
    raise AssertionError(f"La operación debió fallar con {codigo}")


def ejecutar():
    with tempfile.TemporaryDirectory(prefix="flotacore_test_") as temporal:
        with MotorFlotaPy(directorio_datos=temporal) as m:
            assert m.listar_vehiculos() == []
            assert m.registrar_vehiculo(1, "AAA-001", "Kenworth", "T680", 18000, 3) == 1
            assert m.registrar_vehiculo(2, "BBB-002", "Mercedes", "O500", 42, 1) == 2
            assert m.registrar_vehiculo(3, "CCC-003", "Nissan", "NV350", 9.5, 0) == 3
            assert m.registrar_conductor("Ana Ruiz", "LIC-001") == 1
            assert m.registrar_conductor("Luis Mora", "LIC-002") == 2
            rechaza(lambda: m.registrar_vehiculo(3, "AAA-001", "Otro", "Otro", 9, 0), -3)
            assert m.asignar_viaje(1, 1, "Puebla", "CDMX") == 1
            rechaza(lambda: m.asignar_viaje(1, 2, "Puebla", "Veracruz"), -3)
            rechaza(lambda: m.asignar_viaje(2, 1, "Puebla", "Veracruz"), -3)
            rechaza(lambda: m.finalizar_viaje(1, -4), -1)
            assert m.finalizar_viaje(1, 135) == 0
            assert abs(m.consumo_viaje(1) - 43.2) < .001
            assert m.registrar_mantenimiento(1, "2026-10-12", "Cambio de aceite", 1850) == 0
            assert m.reporte_vehiculo(1)[5] == "NO"
            m.cambiar_estado_vehiculo(2, True)
            rechaza(lambda: m.asignar_viaje(2, 2, "Puebla", "CDMX"), -3)
            m.cambiar_estado_vehiculo(2, False)
            assert m.asignar_viaje(2, 2, "Puebla", "Veracruz") == 2
            assert m.listar_viajes()[1][6] == "ACTIVO"
            assert abs(m.costo_total() - (1850 + 135*2.5 + 300)) < .01
            assert m.guardar() == 0
        with MotorFlotaPy(directorio_datos=temporal) as m:
            assert len(m.listar_vehiculos()) == 3
            assert len(m.listar_conductores()) == 2
            assert len(m.listar_viajes()) == 2
            assert len(m.listar_mantenimientos()) == 1
            assert m.listar_vehiculos()[1][6] == "EN_VIAJE"
            assert m.listar_conductores()[1][3] == "0"
            assert m.finalizar_viaje(2, 40) == 0
            assert m.listar_conductores()[1][3] == "1"
            assert m.guardar() == 0
        data = Path(temporal)
        assert all((data / n).exists() for n in ("vehiculos.dat", "conductores.dat", "viajes.dat", "mantenimientos.dat"))
        with (data / "vehiculos.dat").open("a", encoding="utf-8") as f:
            f.write("linea|malformada\n")
        with MotorFlotaPy(directorio_datos=temporal) as m:
            assert m.advertencia_carga == 1
            assert len(m.listar_vehiculos()) == 3
            assert (data / "errores_carga.log").exists()
        (data / "vehiculos.dat").write_text("#VERSION_INCOMPATIBLE\n", encoding="utf-8")
        rechaza(lambda: MotorFlotaPy(directorio_datos=temporal), -4)
    print("Pruebas de integración Python/C++ y persistencia aprobadas.")


if __name__ == "__main__":
    ejecutar()
