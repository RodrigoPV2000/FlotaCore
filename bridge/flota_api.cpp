#define FLOTA_EXPORTS
#include "flota_api.h"
#include "../engine/flota.hpp"
#include <cstring>
#include <exception>
#include <functional>
#include <new>
#include <string>

namespace {
thread_local std::string ultimoError;
fc::MotorFlota& motor(FlotaHandle h) {
    if (!h) throw fc::ErrorFlota(-1, "Motor no inicializado.");
    return *static_cast<fc::MotorFlota*>(h);
}
std::string texto(const char* s) {
    if (!s) throw fc::ErrorFlota(-1, "Un argumento de texto esta vacio (NULL).");
    return s;
}
int ejecutar(const std::function<int()>& fn) {
    try { ultimoError.clear(); return fn(); }
    catch (const fc::ErrorFlota& e) { ultimoError = e.what(); return e.codigo; }
    catch (const std::exception& e) { ultimoError = e.what(); return -99; }
    catch (...) { ultimoError = "Error interno desconocido."; return -99; }
}
int copiar(const std::string& s, char* buf, int tam) {
    if (!buf || tam <= 0) throw fc::ErrorFlota(-1, "Buffer invalido.");
    if (s.size() + 1 > static_cast<size_t>(tam)) throw fc::ErrorFlota(-5, "Buffer insuficiente.");
    std::memcpy(buf, s.c_str(), s.size() + 1);
    return static_cast<int>(s.size());
}
}
extern "C" {
FlotaHandle flota_crear(void) {
    try { ultimoError.clear(); return new fc::MotorFlota(); }
    catch (...) { ultimoError = "No se pudo crear el motor."; return nullptr; }
}
void flota_destruir(FlotaHandle h) { delete static_cast<fc::MotorFlota*>(h); }
int flota_iniciar(FlotaHandle h, const char* dir) {
    return ejecutar([&] { return motor(h).iniciar(texto(dir)); });
}
int flota_guardar(FlotaHandle h) { return ejecutar([&] { motor(h).guardar(); return 0; }); }
int flota_registrar_vehiculo(FlotaHandle h, int tipo, const char* placa, const char* marca,
                           const char* modelo, double x, double y) {
    return ejecutar([&] { return motor(h).flota().registrarVehiculo(tipo, texto(placa), texto(marca), texto(modelo), x, y); });
}
int flota_registrar_conductor(FlotaHandle h, const char* nom, const char* lic) {
    return ejecutar([&] { return motor(h).flota().registrarConductor(texto(nom), texto(lic)); });
}
int flota_asignar_viaje(FlotaHandle h, int idV, int idC, const char* ori, const char* dest) {
    return ejecutar([&] { return motor(h).flota().asignarViaje(idV, idC, texto(ori), texto(dest)); });
}
int flota_finalizar_viaje(FlotaHandle h, int id, double km) {
    return ejecutar([&] { motor(h).flota().finalizarViaje(id, km); return 0; });
}
int flota_registrar_mantenimiento(FlotaHandle h, int id, const char* fecha, const char* desc, double costo) {
    return ejecutar([&] { motor(h).flota().registrarMantenimiento(id, texto(fecha), texto(desc), costo); return 0; });
}
int flota_cambiar_estado_vehiculo(FlotaHandle h, int id, int estado) {
    return ejecutar([&] {
        if (estado != 0 && estado != 1) throw fc::ErrorFlota(-1, "Estado invalido.");
        motor(h).flota().cambiarEstadoVehiculo(id, estado == 1); return 0;
    });
}
int flota_listar_vehiculos(FlotaHandle h, char* buf, int tam) {
    return ejecutar([&] { return copiar(motor(h).flota().listarVehiculos(), buf, tam); });
}
int flota_listar_conductores(FlotaHandle h, char* buf, int tam) {
    return ejecutar([&] { return copiar(motor(h).flota().listarConductores(), buf, tam); });
}
int flota_listar_viajes(FlotaHandle h, char* buf, int tam) {
    return ejecutar([&] { return copiar(motor(h).flota().listarViajes(), buf, tam); });
}
int flota_listar_mantenimientos(FlotaHandle h, char* buf, int tam) {
    return ejecutar([&] { return copiar(motor(h).flota().listarMantenimientos(), buf, tam); });
}
int flota_reporte_vehiculo(FlotaHandle h, int id, char* buf, int tam) {
    return ejecutar([&] { return copiar(motor(h).flota().reporteVehiculo(id), buf, tam); });
}
double flota_costo_total(FlotaHandle h) {
    try { ultimoError.clear(); return motor(h).flota().costoTotalMantenimiento(); }
    catch (const std::exception& e) { ultimoError = e.what(); return -1.0; }
    catch (...) { ultimoError = "Error interno."; return -1.0; }
}
double flota_consumo_viaje(FlotaHandle h, int id) {
    try { ultimoError.clear(); return motor(h).flota().consumoViaje(id); }
    catch (const std::exception& e) { ultimoError = e.what(); return -1.0; }
    catch (...) { ultimoError = "Error interno."; return -1.0; }
}
int flota_ultimo_error(FlotaHandle /* h */, char* buf, int tam) {
    try { return copiar(ultimoError, buf, tam); }
    catch (const fc::ErrorFlota& e) { return e.codigo; }
    catch (...) { return -99; }
}
}
