#include "flota.hpp"
#include <algorithm>
#include <cmath>
#include <iomanip>
#include <sstream>
#include <utility>

namespace fc {
namespace {
void exigir(bool condicion, int codigo, const std::string& mensaje) {
    if (!condicion) throw ErrorFlota(codigo, mensaje);
}
std::string campoObligatorio(std::string valor, const std::string& etiqueta) {
    valor = sanear(std::move(valor));
    exigir(!valor.empty() && valor.find_first_not_of(' ') != std::string::npos, -1, "Falta: " + etiqueta);
    return valor;
}
void validarNoNegativo(double x, const std::string& etiqueta) {
    exigir(std::isfinite(x) && x >= 0, -1, etiqueta + " debe ser un numero no negativo.");
}
EstadoVehiculo vehiculoEstado(const std::string& s) {
    if (s == "DISPONIBLE") return EstadoVehiculo::DISPONIBLE;
    if (s == "EN_VIAJE") return EstadoVehiculo::EN_VIAJE;
    if (s == "EN_MANTENIMIENTO") return EstadoVehiculo::EN_MANTENIMIENTO;
    throw ErrorFlota(-1, "Estado de vehiculo desconocido: " + s);
}
}

std::vector<std::string> separar(const std::string& linea) {
    std::vector<std::string> resultado;
    std::istringstream in(linea);
    std::string parte;
    while (std::getline(in, parte, '|')) resultado.push_back(parte);
    if (!linea.empty() && linea.back() == '|') resultado.emplace_back();
    return resultado;
}
std::string sanear(std::string s) {
    for (char& c : s) if (c == '|' || c == '\n' || c == '\r') c = (c == '|') ? '/' : ' ';
    return s;
}
std::string formatear(double n) {
    std::ostringstream out;
    out << std::fixed << std::setprecision(2) << n;
    return out.str();
}
int entero(const std::string& texto) {
    size_t pos = 0;
    int n = std::stoi(texto, &pos);
    exigir(pos == texto.size(), -1, "Numero entero invalido: " + texto);
    return n;
}
double decimal(const std::string& texto) {
    size_t pos = 0;
    double n = std::stod(texto, &pos);
    exigir(pos == texto.size() && std::isfinite(n), -1, "Numero decimal invalido: " + texto);
    return n;
}
std::string nombreEstado(EstadoVehiculo s) {
    switch (s) {
    case EstadoVehiculo::DISPONIBLE: return "DISPONIBLE";
    case EstadoVehiculo::EN_VIAJE: return "EN_VIAJE";
    case EstadoVehiculo::EN_MANTENIMIENTO: return "EN_MANTENIMIENTO";
    }
    return "DESCONOCIDO";
}
std::string nombreEstado(EstadoViaje s) { return s == EstadoViaje::ACTIVO ? "ACTIVO" : "FINALIZADO"; }

std::string RegistroMantenimiento::serializar() const {
    return std::to_string(idVehiculo) + "|" + sanear(fecha) + "|" + sanear(descripcion) + "|" +
           formatear(costo) + "|" + formatear(kmAlMomento);
}
RegistroMantenimiento RegistroMantenimiento::desdeLinea(const std::string& linea) {
    auto c = separar(linea);
    exigir(c.size() == 5, -1, "Mantenimiento: numero de campos incorrecto.");
    RegistroMantenimiento r;
    r.idVehiculo = entero(c[0]); r.fecha = campoObligatorio(c[1], "fecha");
    r.descripcion = campoObligatorio(c[2], "descripcion");
    r.costo = decimal(c[3]); r.kmAlMomento = decimal(c[4]);
    exigir(r.idVehiculo > 0, -1, "Identificador de vehiculo invalido.");
    validarNoNegativo(r.costo, "Costo"); validarNoNegativo(r.kmAlMomento, "Kilometraje");
    return r;
}

Vehiculo::Vehiculo(int id, std::string placa, std::string marca, std::string modelo)
    : id_(id), placa_(campoObligatorio(std::move(placa), "placa")),
      marca_(campoObligatorio(std::move(marca), "marca")),
      modelo_(campoObligatorio(std::move(modelo), "modelo")) {}
void Vehiculo::acumularKm(double km) { validarNoNegativo(km, "Kilometraje del viaje"); kilometraje_ += km; }
void Vehiculo::registrarMantenimiento(const RegistroMantenimiento& r) { historial_.push_back(r); }
bool Vehiculo::requiereServicio() const {
    double ultimo = historial_.empty() ? 0 : historial_.back().kmAlMomento;
    return kilometraje_ - ultimo >= 10000.0;
}
double Vehiculo::costoMantenimiento() const {
    double total = kilometraje_ * tarifaKm();
    for (const auto& r : historial_) total += r.costo;
    return total;
}
std::string Vehiculo::serializarBase() const {
    return std::to_string(id_) + "|" + tipo() + "|" + sanear(placa_) + "|" +
           sanear(marca_) + "|" + sanear(modelo_) + "|" + formatear(kilometraje_) + "|" + nombreEstado(estado_);
}
void Vehiculo::deserializarBase(const std::vector<std::string>& c) {
    exigir(c.size() == 9, -1, "Vehiculo: numero de campos incorrecto.");
    id_ = entero(c[0]); exigir(id_ > 0, -1, "Identificador de vehiculo invalido.");
    exigir(c[1] == tipo(), -1, "Tipo de vehiculo inesperado.");
    placa_ = campoObligatorio(c[2], "placa");
    marca_ = campoObligatorio(c[3], "marca"); modelo_ = campoObligatorio(c[4], "modelo");
    kilometraje_ = decimal(c[5]); validarNoNegativo(kilometraje_, "Kilometraje");
    estado_ = vehiculoEstado(c[6]);
}

Camion::Camion(int id, std::string placa, std::string marca, std::string modelo, double kg, int ejes)
    : Vehiculo(id, std::move(placa), std::move(marca), std::move(modelo)), capacidadKg_(kg), numEjes_(ejes) {
    exigir(kg > 0 && std::isfinite(kg) && ejes > 0, -1, "Capacidad y ejes deben ser positivos.");
}
double Camion::costoMantenimiento() const { return Vehiculo::costoMantenimiento() + (numEjes_ * 100.0); }
std::string Camion::serializar() const {
    return serializarBase() + "|" + formatear(capacidadKg_) + "|" + std::to_string(numEjes_);
}
void Camion::deserializar(const std::string& linea) {
    auto c = separar(linea); deserializarBase(c);
    capacidadKg_ = decimal(c[7]); numEjes_ = entero(c[8]);
    exigir(capacidadKg_ > 0 && numEjes_ > 0, -1, "Capacidad o ejes invalidos.");
}

Autobus::Autobus(int id, std::string placa, std::string marca, std::string modelo, int asientos, bool clima)
    : Vehiculo(id, std::move(placa), std::move(marca), std::move(modelo)), asientos_(asientos), tieneClima_(clima) {
    exigir(asientos > 0, -1, "Asientos debe ser positivo.");
}
std::string Autobus::serializar() const {
    return serializarBase() + "|" + std::to_string(asientos_) + "|" + (tieneClima_ ? "1" : "0");
}
void Autobus::deserializar(const std::string& linea) {
    auto c = separar(linea); deserializarBase(c);
    asientos_ = entero(c[7]); int clima = entero(c[8]);
    exigir(asientos_ > 0 && (clima == 0 || clima == 1), -1, "Asientos o clima invalidos.");
    tieneClima_ = clima == 1;
}

Utilitario::Utilitario(int id, std::string placa, std::string marca, std::string modelo, double volumen)
    : Vehiculo(id, std::move(placa), std::move(marca), std::move(modelo)), volumenM3_(volumen) {
    exigir(volumen > 0 && std::isfinite(volumen), -1, "Volumen debe ser positivo.");
}
std::string Utilitario::serializar() const { return serializarBase() + "|" + formatear(volumenM3_) + "|0"; }
void Utilitario::deserializar(const std::string& linea) {
    auto c = separar(linea); deserializarBase(c);
    volumenM3_ = decimal(c[7]); exigir(volumenM3_ > 0, -1, "Volumen invalido.");
    exigir(c[8] == "0", -1, "Campo reservado invalido.");
}

std::string Conductor::serializar() const {
    return std::to_string(id) + "|" + sanear(nombre) + "|" + sanear(licencia) + "|" + (disponible ? "1" : "0");
}
void Conductor::deserializar(const std::string& linea) {
    auto c = separar(linea); exigir(c.size() == 4, -1, "Conductor: campos incorrectos.");
    id = entero(c[0]); exigir(id > 0, -1, "ID de conductor invalido.");
    nombre = campoObligatorio(c[1], "nombre"); licencia = campoObligatorio(c[2], "licencia");
    int d = entero(c[3]); exigir(d == 0 || d == 1, -1, "Disponibilidad invalida."); disponible = d != 0;
}
std::string Viaje::serializar() const {
    return std::to_string(id) + "|" + std::to_string(idVehiculo) + "|" + std::to_string(idConductor) + "|" +
           sanear(origen) + "|" + sanear(destino) + "|" + formatear(km) + "|" + nombreEstado(estado);
}
void Viaje::deserializar(const std::string& linea) {
    auto c = separar(linea); exigir(c.size() == 7, -1, "Viaje: campos incorrectos.");
    id = entero(c[0]); idVehiculo = entero(c[1]); idConductor = entero(c[2]);
    exigir(id > 0 && idVehiculo > 0 && idConductor > 0, -1, "Identificador de viaje invalido.");
    origen = campoObligatorio(c[3], "origen"); destino = campoObligatorio(c[4], "destino");
    km = decimal(c[5]); validarNoNegativo(km, "Kilometraje");
    exigir(c[6] == "ACTIVO" || c[6] == "FINALIZADO", -1, "Estado de viaje invalido.");
    estado = c[6] == "ACTIVO" ? EstadoViaje::ACTIVO : EstadoViaje::FINALIZADO;
}

Vehiculo& Flota::buscarVehiculo(int id) {
    for (auto& v : vehiculos_) if (v->id() == id) return *v;
    throw ErrorFlota(-2, "No se encontro el vehiculo con ID " + std::to_string(id));
}
const Vehiculo& Flota::buscarVehiculo(int id) const {
    for (const auto& v : vehiculos_) if (v->id() == id) return *v;
    throw ErrorFlota(-2, "No se encontro el vehiculo con ID " + std::to_string(id));
}
Conductor& Flota::buscarConductor(int id) {
    for (auto& c : conductores_) if (c.id == id) return c;
    throw ErrorFlota(-2, "No se encontro el conductor con ID " + std::to_string(id));
}
Viaje& Flota::buscarViaje(int id) {
    for (auto& v : viajes_) if (v.id == id) return v;
    throw ErrorFlota(-2, "No se encontro el viaje con ID " + std::to_string(id));
}
int Flota::registrarVehiculo(int tipo, std::string placa, std::string marca, std::string modelo, double e1, double e2) {
    placa = campoObligatorio(placa, "placa");
    for (const auto& v : vehiculos_) exigir(v->placa() != placa, -3, "La placa ya existe: " + placa);
    std::unique_ptr<Vehiculo> creado;
    int id = proximoVehiculo_;
    if (tipo == 1) {
        exigir(std::isfinite(e2) && e2 >= 1 && e2 <= 100 && e2 == std::floor(e2), -1, "Ejes debe ser entero positivo.");
        creado.reset(new Camion(id, placa, marca, modelo, e1, static_cast<int>(e2)));
    } else if (tipo == 2) {
        exigir(std::isfinite(e1) && e1 >= 1 && e1 <= 1000 && e1 == std::floor(e1), -1, "Asientos debe ser entero positivo.");
        exigir(e2 == 0 || e2 == 1, -1, "Clima debe ser 0 o 1.");
        creado.reset(new Autobus(id, placa, marca, modelo, static_cast<int>(e1), e2 == 1));
    } else if (tipo == 3) {
        creado.reset(new Utilitario(id, placa, marca, modelo, e1));
    } else throw ErrorFlota(-1, "Tipo desconocido (1=Camion, 2=Autobus, 3=Utilitario).");
    vehiculos_.push_back(std::move(creado)); ++proximoVehiculo_;
    return id;
}
int Flota::registrarConductor(std::string nombre, std::string licencia) {
    Conductor c;
    c.id = proximoConductor_;
    c.nombre = campoObligatorio(nombre, "nombre"); c.licencia = campoObligatorio(licencia, "licencia");
    for (const auto& existente : conductores_) {
        exigir(existente.licencia != c.licencia, -3, "Ya existe la licencia: " + c.licencia);
    }
    conductores_.push_back(std::move(c)); ++proximoConductor_;
    return proximoConductor_ - 1;
}
int Flota::asignarViaje(int iv, int ic, std::string origen, std::string destino) {
    Vehiculo& v = buscarVehiculo(iv);
    Conductor& c = buscarConductor(ic);
    exigir(v.estado() == EstadoVehiculo::DISPONIBLE, -3, "El vehiculo no esta disponible.");
    exigir(c.disponible, -3, "El conductor tiene un viaje activo.");
    Viaje t;
    t.id = proximoViaje_; t.idVehiculo = iv; t.idConductor = ic;
    t.origen = campoObligatorio(origen, "origen"); t.destino = campoObligatorio(destino, "destino");
    viajes_.push_back(std::move(t));
    v.estado(EstadoVehiculo::EN_VIAJE); c.disponible = false;
    return proximoViaje_++;
}
void Flota::finalizarViaje(int id, double km) {
    validarNoNegativo(km, "Kilometraje del viaje");
    Viaje& viaje = buscarViaje(id);
    exigir(viaje.estado == EstadoViaje::ACTIVO, -3, "Este viaje ya fue finalizado.");
    Vehiculo& v = buscarVehiculo(viaje.idVehiculo);
    Conductor& c = buscarConductor(viaje.idConductor);
    viaje.km = km; viaje.estado = EstadoViaje::FINALIZADO;
    v.acumularKm(km); v.estado(EstadoVehiculo::DISPONIBLE); c.disponible = true;
}
void Flota::registrarMantenimiento(int id, std::string fecha, std::string descripcion, double costo) {
    validarNoNegativo(costo, "Costo de servicio");
    Vehiculo& v = buscarVehiculo(id);
    exigir(v.estado() != EstadoVehiculo::EN_VIAJE, -3, "No se puede dar mantenimiento durante un viaje.");
    RegistroMantenimiento r;
    r.idVehiculo = id; r.fecha = campoObligatorio(fecha, "fecha");
    r.descripcion = campoObligatorio(descripcion, "descripcion"); r.costo = costo; r.kmAlMomento = v.kilometraje();
    v.registrarMantenimiento(r);
}
void Flota::cambiarEstadoVehiculo(int id, bool mantenimiento) {
    Vehiculo& v = buscarVehiculo(id);
    exigir(v.estado() != EstadoVehiculo::EN_VIAJE, -3, "No se puede cambiar un vehiculo que esta en viaje.");
    v.estado(mantenimiento ? EstadoVehiculo::EN_MANTENIMIENTO : EstadoVehiculo::DISPONIBLE);
}
std::string Flota::listarVehiculos() const {
    std::ostringstream out;
    for (const auto& v : vehiculos_) out << v->id() << "|" << v->tipo() << "|" << v->placa() << "|" <<
        v->marca() << "|" << v->modelo() << "|" << formatear(v->kilometraje()) << "|" << nombreEstado(v->estado()) << '\n';
    return out.str();
}
std::string Flota::listarConductores() const {
    std::ostringstream out;
    for (const auto& c : conductores_) out << c.serializar() << '\n';
    return out.str();
}
std::string Flota::listarViajes() const {
    std::ostringstream out;
    for (const auto& v : viajes_) out << v.serializar() << '\n';
    return out.str();
}
std::string Flota::listarMantenimientos() const {
    std::ostringstream out;
    for (const auto& v : vehiculos_) for (const auto& r : v->historial()) out << r.serializar() << '\n';
    return out.str();
}
std::string Flota::reporteVehiculo(int id) const {
    const Vehiculo& v = buscarVehiculo(id);
    return std::to_string(v.id()) + "|" + v.tipo() + "|" + v.placa() + "|" +
        formatear(v.kilometraje()) + "|" + formatear(v.costoMantenimiento()) + "|" +
        (v.requiereServicio() ? "SI" : "NO") + "|" + nombreEstado(v.estado()) + "|" +
        formatear(v.consumoEstimado(100));
}
double Flota::consumoViaje(int id) const {
    for (const auto& viaje : viajes_) {
        if (viaje.id == id) return buscarVehiculo(viaje.idVehiculo).consumoEstimado(viaje.km);
    }
    throw ErrorFlota(-2, "No se encontro el viaje con ID " + std::to_string(id));
}
double Flota::costoTotalMantenimiento() const {
    double total = 0;
    for (const auto& v : vehiculos_) total += v->costoMantenimiento();
    return total;
}
int MotorFlota::iniciar(const std::string& directorio) {
    std::unique_ptr<RepositorioArchivo> repo(new RepositorioArchivo(directorio));
    Flota datos;
    int advertencias = repo->cargar(datos);
    flota_ = std::move(datos);
    repositorio_ = std::move(repo);
    return advertencias;
}
void MotorFlota::guardar() {
    exigir(static_cast<bool>(repositorio_), -4, "Debe iniciar el repositorio primero.");
    repositorio_->guardar(flota_);
}
} // namespace fc
