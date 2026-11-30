#include "../engine/flota.hpp"
#include <cassert>
#include <cmath>
#include <iostream>
using namespace fc;

int main() {
    Flota f;
    int camion = f.registrarVehiculo(1, "AAA-001", "Kenworth", "T680", 18000, 3);
    assert(camion == 1); // 1
    assert(f.registrarVehiculo(2, "BBB-002", "Mercedes", "O500", 42, 1) == 2); // 2
    assert(f.registrarVehiculo(3, "CCC-003", "Nissan", "NV350", 9.5, 0) == 3); // 3
    assert(f.listarVehiculos().find("AAA-001") != std::string::npos); // 4
    assert(f.registrarConductor("Ana Ruiz", "LIC-01") == 1); // 5
    assert(f.registrarConductor("Luis Mora", "LIC-02") == 2); // 6
    try { f.registrarVehiculo(3, "AAA-001", "Otro", "X", 1, 0); assert(false); }
    catch (const ErrorFlota& e) { assert(e.codigo == -3); } // 7
    int viaje = f.asignarViaje(1, 1, "Puebla", "CDMX");
    assert(viaje == 1); // 8
    assert(f.buscarVehiculo(1).estado() == EstadoVehiculo::EN_VIAJE); // 9
    assert(!f.buscarConductor(1).disponible); // 10
    try { f.asignarViaje(1, 2, "Puebla", "Tlaxcala"); assert(false); }
    catch (const ErrorFlota& e) { assert(e.codigo == -3); } // 11
    try { f.asignarViaje(2, 1, "Puebla", "Veracruz"); assert(false); }
    catch (const ErrorFlota& e) { assert(e.codigo == -3); } // 12
    try { f.finalizarViaje(1, -5); assert(false); }
    catch (const ErrorFlota& e) { assert(e.codigo == -1); } // 13
    f.finalizarViaje(viaje, 135);
    assert(f.buscarVehiculo(1).kilometraje() == 135); // 14
    assert(f.buscarConductor(1).disponible); // 15
    assert(f.buscarVehiculo(1).estado() == EstadoVehiculo::DISPONIBLE); // 16
    f.registrarMantenimiento(1, "2026-10-12", "Aceite", 1850);
    assert(f.buscarVehiculo(1).historial().size() == 1); // 17
    assert(std::abs(f.buscarVehiculo(1).costoMantenimiento() - (1850+135*2.50+3*100.0)) < .001); // 18
    assert(std::abs(f.buscarVehiculo(1).consumoEstimado(100) - 32) < .001); // 19
    f.cambiarEstadoVehiculo(2, true);
    try { f.asignarViaje(2, 2, "Puebla", "Veracruz"); assert(false); }
    catch (const ErrorFlota& e) { assert(e.codigo == -3); } // 20
    f.cambiarEstadoVehiculo(2, false);
    assert(f.asignarViaje(2, 2, "Puebla", "Veracruz") == 2); // 21
    assert(f.costoTotalMantenimiento() >= f.buscarVehiculo(1).costoMantenimiento()); // 22
    assert(std::abs(f.consumoViaje(1) - 43.2) < 0.001); // 23
    std::cout << "23 pruebas C++ aprobadas.\n";
}
