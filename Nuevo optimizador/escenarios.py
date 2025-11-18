import numpy as np

class EscenarioVespertino:
    """
    Clase para gestionar el escenario de tráfico vespertino.
    Contiene los datos de configuración del escenario (ej. 17:00 a 19:00).
    """
    
    def __init__(self, nombre, hora_inicio, hora_fin, flujo_base_vph):
        self.nombre = nombre
        self.hora_inicio = hora_inicio
        self.hora_fin = hora_fin
        self.flujo_base_vph = flujo_base_vph 
        self.capacidad_base_vph = 5000 
        print(f" Escenario '{self.nombre}' cargado: {self.hora_inicio}-{self.hora_fin} hrs.")


class EscenarioMatutino:
    """
    Clase para gestionar el escenario de tráfico matutino.
    Define las condiciones de demanda y horario para la optimización AM.
    """
    
    def __init__(self, nombre, hora_inicio, hora_fin, flujo_base_vph):
        self.nombre = nombre
        self.hora_inicio = hora_inicio
        self.hora_fin = hora_fin
        # Se define el flujo base, que luego usará SUMO para generar demanda.
        self.flujo_base_vph = flujo_base_vph 
        self.capacidad_base_vph = 5000 
        print(f" Escenario '{self.nombre}' cargado: {self.hora_inicio}-{self.hora_fin} hrs.")
    