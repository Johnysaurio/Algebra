
import numpy as np
import json
import time
import traci

# --- 1. IMPORTAR LAS PIEZAS DEL PROYECTO ---
try:
    # Importa el "Motor" (GP+PSO) y sus configuraciones
    from gp_pso_engine import run_mof_cycle, mock_objective_function, BOUNDS_D12
    
    # Importa los "Planos" (Definiciones de Escenarios)
    from escenarios import EscenarioVespertino,EscenarioMatutino
except ImportError as e:
    print(f"ERROR: No se pudo importar un módulo: {e}")
    print("Asegúrate de tener los 4 archivos en la misma carpeta:")
    print("1. main.py, 2. pso_optimizer.py, 3. gp_pso_engine.py, 4. escenarios.py")
    exit()

# =================================================================
# 2. CONFIGURACIÓN DEL PROYECTO MAESTRO
# =================================================================

# Cumple el objetivo: "Lógica de Optimización por Bloques" (9 veces)
BLOQUES_DE_SEMAFOROS = [
    {"nombre": "Bloque 1: Plaza del Sol", "id": "B1"},
    {"nombre": "Bloque 2: La Calma", "id": "B2"},
    {"nombre": "Bloque 3: Las Águilas", "id": "B3"},
    {"nombre": "Bloque 4: Periférico", "id": "B4"},
    {"nombre": "Bloque 5: Iteso", "id": "B5"},
    {"nombre": "Bloque 6: El Mante", "id": "B6"},
    {"nombre": "Bloque 7: Santa Anita", "id": "B7"},
    {"nombre": "Bloque 8: San Agustín", "id": "B8"},
    {"nombre": "Bloque 9: Lomas del Sur", "id": "B9"},
]

ESCENARIOS = {
    # --- 🔵 ESCENARIOS MATUTINOS ---
    "Matutino_Normal": EscenarioMatutino(
        nombre="Matutino - Tráfico Normal (07:00-09:00)",
        hora_inicio="07:00", hora_fin="09:00",
        flujo_base_vph=3800 # Flujo base AM
    ),
    "Matutino_AltoTrafico": EscenarioMatutino(
        nombre="Matutino - Tráfico Alto (07:00-09:00)",
        hora_inicio="07:00", hora_fin="09:00",
        flujo_base_vph=5832 # Basado en datos reales de demanda pico AM
    ),
    # --- ESCENARIOS VESPERTINOS ---
    "Vespertino_Normal": EscenarioVespertino(
        nombre="Vespertino - Tráfico Normal (17:00-19:00)",
        hora_inicio="17:00", hora_fin="19:00",
        flujo_base_vph=4000
    ),
    "Vespertino_AltoTrafico": EscenarioVespertino(
        nombre="Vespertino - Tráfico Alto (17:00-19:00)",
        hora_inicio="17:00", hora_fin="19:00",
        flujo_base_vph=6100 # Basado en datos reales de demanda pico PM
    )
}

# --- 3. "PUENTE" A SUMO/TraCI ---
def funcion_objetivo_sumo(X_params, id_bloque, id_escenario):
    """
    Este es el "puente" a la simulación lenta.
    POR AHORA, llama al MOCK.
    En el futuro, el equipo de SUMO reemplazará la llamada a 'mock_objective_function'
    por su código real de TraCI.
    """
    # print(f"  [SUMO]: Simulando Bloque '{id_bloque}' en Escenario '{id_escenario}'...")
    
    # --- LLAMADA A LA SIMULACIÓN ---
    costo = mock_objective_function(X_params, delay_seconds=0.01) # Usamos delay bajo para prueba rápida
    
    return costo

# =================================================================
# 4. EJECUCIÓN DEL ORQUESTADOR 
# =================================================================
print("="*60)
print("===== INICIANDO OPTIMIZACIÓN MAESTRA PARA LÓPEZ MATEOS =====")
print("="*60)

# Este diccionario guardará el "entregable final"
resultados_finales_para_sumo = {}
start_time_total = time.time()

for nombre_esc, escenario_obj in ESCENARIOS.items():
    print(f"\n---  Escenario: {escenario_obj.nombre} ---")
    resultados_finales_para_sumo[nombre_esc] = {}
    
    for bloque_info in BLOQUES_DE_SEMAFOROS:
        id_bloque = bloque_info['id']
        nombre_bloque = bloque_info['nombre']
        print(f"\n  --- 🚦 Optimizando Bloque: {nombre_bloque} ---")
        
        start_time_bloque = time.time()
        
        def obj_func_para_este_ciclo(X):
            return funcion_objetivo_sumo(X, id_bloque, nombre_esc)


        limites_bloque = BOUNDS_D12 

        X_optimo, Y_optimo = run_mof_cycle(
            objective_func=obj_func_para_este_ciclo,
            limites=limites_bloque,
            n_dims=12,
            n_initial=20, # Muestras fijas (recomendadas para sumo) #NO MODIFICAR
            n_iter_mof=60  # Iteraciones del motor #NO MODIFICAR
        )
        
        print(f"  ---  Resultado para '{nombre_bloque}': Costo={Y_optimo:.4f}")
        resultados_finales_para_sumo[nombre_esc][id_bloque] = list(X_optimo)
        
        t_bloque = time.time() - start_time_bloque
        print(f"  (Tiempo bloque: {t_bloque:.2f}s)")

# =================================================================
# 5. ENTREGABLE FINAL (Los "Datos Clave" para el equipo SUMO)
# =================================================================
print("\n\n" + "="*60)
print("=====  OPTIMIZACIÓN MAESTRA FINALIZADA =====")
print(f"Tiempo total: {(time.time() - start_time_total):.2f} segundos")

nombre_archivo_salida = "entregable_sumo_datos_clave.json"

try:
    with open(nombre_archivo_salida, 'w') as f:
        json.dump(resultados_finales_para_sumo, f, indent=4)
    print(f"\n ¡Éxito! Resultados guardados en '{nombre_archivo_salida}'")
    
except Exception as e:
    print(f"\n Error al guardar el archivo JSON: {e}")