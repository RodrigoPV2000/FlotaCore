#pragma once
#include <memory>
#include <stdexcept>
#include <string>
#include <vector>

namespace fc {

struct ErrorFlota : std::runtime_error {
    int codigo;
    ErrorFlota(int c, const std::string& m) : std::runtime_error(m), codigo(c) {}
};

struct IPersistible {
    virtual ~IPersistible() = default;
    virtual std::string serializar() const = 0;
    virtual void deserializar(const std::string& linea) = 0;
};

enum class EstadoVehiculo { DISPONIBLE, EN_VIAJE, EN_MANTENIMIENTO };
enum class EstadoViaje { ACTIVO, FINALIZADO };
std::vector<std::string> separar(const std::string& linea);
std::string sanear(std::string texto);
std::string formatear(double valor);
std::string nombreEstado(EstadoVehiculo estado);
std::string nombreEstado(EstadoViaje estado);
int entero(const std::string& texto);
double decimal(const std::string& texto);

struct RegistroMantenimiento {
    int idVehiculo = 0;
    std::string fecha;
    std::string descripcion;
    double costo = 0;
    double kmAlMomento = 0;
    std::string serializar() const;
    static RegistroMantenimiento desdeLinea(const std::string& linea);
};

class Vehiculo : public IPersistible {
protected:
    int id_ = 0;
    std::string placa_, marca_, modelo_;
    double kilometraje_ = 0;
    EstadoVehiculo estado_ = EstadoVehiculo::DISPONIBLE;
    std::vector<RegistroMantenimiento> historial_;
    std::string serializarBase() const;
    void deserializarBase(const std::vector<std::string>& campos);
public:
    Vehiculo() = default;
    Vehiculo(int id, std::string placa, std::string marca, std::string modelo);
    ~Vehiculo() override = default;
    int id() const { return id_; }
    const std::string& placa() const { return placa_; }
    const std::string& marca() const { return marca_; }
    const std::string& modelo() const { return modelo_; }
    double kilometraje() const { return kilometraje_; }
    EstadoVehiculo estado() const { return estado_; }
    const std::vector<RegistroMantenimiento>& historial() const { return historial_; }
    void estado(EstadoVehiculo nuevo) { estado_ = nuevo; }
    void acumularKm(double km);
    void registrarMantenimiento(const RegistroMantenimiento& registro);
    bool requiereServicio() const;
    virtual std::string tipo() const = 0;
    virtual double tarifaKm() const = 0;
    virtual double consumoEstimado(double km) const = 0;
    virtual double costoMantenimiento() const;
};

class Camion final : public Vehiculo {
    double capacidadKg_ = 0;
    int numEjes_ = 0;
public:
    Camion() = default;
    Camion(int id, std::string placa, std::string marca, std::string modelo, double capacidadKg, int ejes);
    std::string tipo() const override { return "CAMION"; }
    double tarifaKm() const override { return 2.50; }
    double consumoEstimado(double km) const override { return km * .32; }
    double costoMantenimiento() const override;
    std::string serializar() const override;
    void deserializar(const std::string& linea) override;
};

class Autobus final : public Vehiculo {
    int asientos_ = 0;
    bool tieneClima_ = false;
public:
    Autobus() = default;
    Autobus(int id, std::string placa, std::string marca, std::string modelo, int asientos, bool clima);
    std::string tipo() const override { return "AUTOBUS"; }
    double tarifaKm() const override { return 3.20; }
    double consumoEstimado(double km) const override { return km * .28; }
    std::string serializar() const override;
    void deserializar(const std::string& linea) override;
};

class Utilitario final : public Vehiculo {
    double volumenM3_ = 0;
public:
    Utilitario() = default;
    Utilitario(int id, std::string placa, std::string marca, std::string modelo, double volumen);
    std::string tipo() const override { return "UTILITARIO"; }
    double tarifaKm() const override { return 1.40; }
    double consumoEstimado(double km) const override { return km * .11; }
    std::string serializar() const override;
    void deserializar(const std::string& linea) override;
};

class Conductor : public IPersistible {
public:
    int id = 0;
    std::string nombre, licencia;
    bool disponible = true;
    std::string serializar() const override;
    void deserializar(const std::string& linea) override;
};

class Viaje : public IPersistible {
public:
    int id = 0, idVehiculo = 0, idConductor = 0;
    std::string origen, destino;
    double km = 0;
    EstadoViaje estado = EstadoViaje::ACTIVO;
    std::string serializar() const override;
    void deserializar(const std::string& linea) override;
};

class RepositorioArchivo;
class Flota {
    friend class RepositorioArchivo;
    std::vector<std::unique_ptr<Vehiculo>> vehiculos_;
    std::vector<Conductor> conductores_;
    std::vector<Viaje> viajes_;
    int proximoVehiculo_ = 1, proximoConductor_ = 1, proximoViaje_ = 1;
public:
    Vehiculo& buscarVehiculo(int id);
    const Vehiculo& buscarVehiculo(int id) const;
    Conductor& buscarConductor(int id);
    Viaje& buscarViaje(int id);
    int registrarVehiculo(int tipo, std::string placa, std::string marca, std::string modelo, double extra1, double extra2);
    int registrarConductor(std::string nombre, std::string licencia);
    int asignarViaje(int idVehiculo, int idConductor, std::string origen, std::string destino);
    void finalizarViaje(int idViaje, double km);
    void registrarMantenimiento(int idVehiculo, std::string fecha, std::string descripcion, double costo);
    void cambiarEstadoVehiculo(int idVehiculo, bool mantenimiento);
    std::string listarVehiculos() const;
    std::string listarConductores() const;
    std::string listarViajes() const;
    std::string listarMantenimientos() const;
    std::string reporteVehiculo(int id) const;
    double consumoViaje(int id) const;
    double costoTotalMantenimiento() const;
};

class RepositorioArchivo {
    std::string directorio_;
public:
    explicit RepositorioArchivo(std::string directorio);
    int cargar(Flota& flota) const;
    void guardar(const Flota& flota) const;
};

class MotorFlota {
    Flota flota_;
    std::unique_ptr<RepositorioArchivo> repositorio_;
public:
    int iniciar(const std::string& directorio);
    void guardar();
    Flota& flota() { return flota_; }
    const Flota& flota() const { return flota_; }
};

} // namespace fc
