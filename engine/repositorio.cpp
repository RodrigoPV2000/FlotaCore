#include "flota.hpp"
#include <filesystem>
#include <fstream>
#include <sstream>

namespace fc {
namespace fs = std::filesystem;
namespace {
struct TipoArchivo { const char* nombre; const char* entidad; };
const TipoArchivo archivos[] = {{"vehiculos.dat", "vehiculos"}, {"conductores.dat", "conductores"},
                               {"mantenimientos.dat", "mantenimientos"}, {"viajes.dat", "viajes"}};
std::string encabezado(const char* entidad) { return "#FLOTA|v1|" + std::string(entidad); }
void escribirSeguro(const fs::path& ruta, const std::string& contenido) {
    const fs::path temporal = ruta.string() + ".tmp";
    {
        std::ofstream out(temporal, std::ios::binary | std::ios::trunc);
        if (!out) throw ErrorFlota(-4, "No se pudo crear archivo temporal: " + temporal.string());
        out << contenido;
        out.flush();
        if (!out) throw ErrorFlota(-4, "Error escribiendo: " + temporal.string());
    }
    try {
        if (fs::exists(ruta)) {
            fs::copy_file(ruta, ruta.string() + ".bak", fs::copy_options::overwrite_existing);
            fs::remove(ruta); // requerido para sustitucion compatible con Windows
        }
        fs::rename(temporal, ruta);
    } catch (const std::exception& e) {
        try {
            if (!fs::exists(ruta) && fs::exists(ruta.string() + ".bak"))
                fs::copy_file(ruta.string() + ".bak", ruta);
        } catch (...) {}
        throw ErrorFlota(-4, "Error al guardar " + ruta.string() + ": " + e.what());
    }
}
}

RepositorioArchivo::RepositorioArchivo(std::string directorio) : directorio_(std::move(directorio)) {
    if (directorio_.empty()) throw ErrorFlota(-1, "Directorio vacio.");
}
int RepositorioArchivo::cargar(Flota& f) const {
    const fs::path dir(directorio_);
    try { fs::create_directories(dir); }
    catch (const std::exception& e) { throw ErrorFlota(-4, "No se pudo abrir directorio de datos: " + std::string(e.what())); }
    // Validar encabezados antes de modificar la flota; un archivo incompatible no se carga parcialmente.
    for (const auto& info : archivos) {
        fs::path ruta = dir / info.nombre;
        if (!fs::exists(ruta)) continue;
        std::ifstream in(ruta, std::ios::binary);
        if (!in) throw ErrorFlota(-4, "No se puede leer " + ruta.string());
        std::string cabecera;
        if (!std::getline(in, cabecera) || cabecera != encabezado(info.entidad))
            throw ErrorFlota(-4, "Encabezado o version no valida en " + ruta.string() + "; revise archivo .bak");
    }
    f = Flota();
    int errores = 0;
    std::ofstream log;
    auto registrarError = [&](const std::string& archivo, int linea, const std::string& detalle) {
        if (!log.is_open()) log.open(dir / "errores_carga.log", std::ios::app);
        if (log) log << archivo << ":" << linea << ": " << detalle << '\n';
        ++errores;
    };
    for (const auto& info : archivos) {
        fs::path ruta = dir / info.nombre;
        if (!fs::exists(ruta)) continue;
        std::ifstream in(ruta, std::ios::binary);
        std::string linea;
        std::getline(in, linea); // encabezado validado
        int numeroLinea = 1;
        while (std::getline(in, linea)) {
            ++numeroLinea;
            if (!linea.empty() && linea.back() == '\r') linea.pop_back();
            if (linea.empty() || linea[0] == '#') continue;
            try {
                if (std::string(info.entidad) == "vehiculos") {
                    auto c = separar(linea);
                    if (c.size() != 9) throw ErrorFlota(-1, "Vehiculo: campos incorrectos.");
                    std::unique_ptr<Vehiculo> vehiculo;
                    if (c[1] == "CAMION") vehiculo.reset(new Camion());
                    else if (c[1] == "AUTOBUS") vehiculo.reset(new Autobus());
                    else if (c[1] == "UTILITARIO") vehiculo.reset(new Utilitario());
                    else throw ErrorFlota(-1, "Tipo de vehiculo desconocido.");
                    vehiculo->deserializar(linea);
                    for (const auto& v : f.vehiculos_) {
                        if (v->id() == vehiculo->id() || v->placa() == vehiculo->placa())
                            throw ErrorFlota(-1, "ID o placa de vehiculo duplicada.");
                    }
                    f.proximoVehiculo_ = std::max(f.proximoVehiculo_, vehiculo->id() + 1);
                    f.vehiculos_.push_back(std::move(vehiculo));
                } else if (std::string(info.entidad) == "conductores") {
                    Conductor c; c.deserializar(linea);
                    for (const auto& existente : f.conductores_) {
                        if (existente.id == c.id || existente.licencia == c.licencia)
                            throw ErrorFlota(-1, "ID o licencia duplicados.");
                    }
                    f.proximoConductor_ = std::max(f.proximoConductor_, c.id + 1);
                    f.conductores_.push_back(c);
                } else if (std::string(info.entidad) == "mantenimientos") {
                    auto r = RegistroMantenimiento::desdeLinea(linea);
                    f.buscarVehiculo(r.idVehiculo).registrarMantenimiento(r);
                } else if (std::string(info.entidad) == "viajes") {
                    Viaje v; v.deserializar(linea);
                    f.buscarVehiculo(v.idVehiculo); f.buscarConductor(v.idConductor);
                    for (const auto& existente : f.viajes_) {
                        if (existente.id == v.id) throw ErrorFlota(-1, "ID de viaje duplicado.");
                        if (v.estado == EstadoViaje::ACTIVO && existente.estado == EstadoViaje::ACTIVO &&
                            (existente.idVehiculo == v.idVehiculo || existente.idConductor == v.idConductor))
                            throw ErrorFlota(-1, "Viajes activos duplicados para el mismo recurso.");
                    }
                    if (v.estado == EstadoViaje::ACTIVO && f.buscarVehiculo(v.idVehiculo).estado() == EstadoVehiculo::EN_MANTENIMIENTO)
                        throw ErrorFlota(-1, "Viaje activo con vehiculo en mantenimiento.");
                    f.proximoViaje_ = std::max(f.proximoViaje_, v.id + 1);
                    f.viajes_.push_back(v);
                }
            } catch (const std::exception& e) { registrarError(info.nombre, numeroLinea, e.what()); }
        }
    }
    for (auto& v : f.vehiculos_) {
        if (v->estado() != EstadoVehiculo::EN_MANTENIMIENTO) v->estado(EstadoVehiculo::DISPONIBLE);
    }
    for (auto& c : f.conductores_) c.disponible = true;
    for (const auto& v : f.viajes_) {
        if (v.estado == EstadoViaje::ACTIVO) {
            f.buscarVehiculo(v.idVehiculo).estado(EstadoVehiculo::EN_VIAJE);
            f.buscarConductor(v.idConductor).disponible = false;
        }
    }
    return errores ? 1 : 0;
}
void RepositorioArchivo::guardar(const Flota& f) const {
    const fs::path dir(directorio_);
    try { fs::create_directories(dir); }
    catch (const std::exception& e) { throw ErrorFlota(-4, e.what()); }
    std::ostringstream v, c, m, t;
    v << encabezado("vehiculos") << '\n';
    c << encabezado("conductores") << '\n';
    m << encabezado("mantenimientos") << '\n';
    t << encabezado("viajes") << '\n';
    for (const auto& vehiculo : f.vehiculos_) {
        v << vehiculo->serializar() << '\n';
        for (const auto& r : vehiculo->historial()) m << r.serializar() << '\n';
    }
    for (const auto& conductor : f.conductores_) c << conductor.serializar() << '\n';
    for (const auto& viaje : f.viajes_) t << viaje.serializar() << '\n';
    escribirSeguro(dir / "vehiculos.dat", v.str());
    escribirSeguro(dir / "conductores.dat", c.str());
    escribirSeguro(dir / "mantenimientos.dat", m.str());
    escribirSeguro(dir / "viajes.dat", t.str());
}
} // namespace fc
