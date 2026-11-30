#pragma once
#ifdef _WIN32
# ifdef FLOTA_EXPORTS
#  define FLOTA_API __declspec(dllexport)
# else
#  define FLOTA_API __declspec(dllimport)
# endif
#else
# define FLOTA_API __attribute__((visibility("default")))
#endif
#ifdef __cplusplus
extern "C" {
#endif

typedef void* FlotaHandle;
FLOTA_API FlotaHandle flota_crear(void);
FLOTA_API void flota_destruir(FlotaHandle h);
FLOTA_API int flota_iniciar(FlotaHandle h, const char* dir);
FLOTA_API int flota_guardar(FlotaHandle h);
FLOTA_API int flota_registrar_vehiculo(FlotaHandle h, int tipo, const char* placa,
                                     const char* marca, const char* modelo, double extra1, double extra2);
FLOTA_API int flota_registrar_conductor(FlotaHandle h, const char* nombre, const char* licencia);
FLOTA_API int flota_asignar_viaje(FlotaHandle h, int idV, int idC, const char* origen, const char* destino);
FLOTA_API int flota_finalizar_viaje(FlotaHandle h, int idViaje, double km);
FLOTA_API int flota_registrar_mantenimiento(FlotaHandle h, int idV, const char* fecha,
                                          const char* descripcion, double costo);
FLOTA_API int flota_cambiar_estado_vehiculo(FlotaHandle h, int idV, int enMantenimiento);
FLOTA_API int flota_listar_vehiculos(FlotaHandle h, char* buffer, int tam);
FLOTA_API int flota_listar_conductores(FlotaHandle h, char* buffer, int tam);
FLOTA_API int flota_listar_viajes(FlotaHandle h, char* buffer, int tam);
FLOTA_API int flota_listar_mantenimientos(FlotaHandle h, char* buffer, int tam);
FLOTA_API int flota_reporte_vehiculo(FlotaHandle h, int id, char* buffer, int tam);
FLOTA_API double flota_costo_total(FlotaHandle h);
FLOTA_API double flota_consumo_viaje(FlotaHandle h, int idViaje);
FLOTA_API int flota_ultimo_error(FlotaHandle h, char* buffer, int tam);
#ifdef __cplusplus
}
#endif
