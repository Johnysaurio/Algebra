
import numpy as np
import time
from scipy.stats import norm, uniform
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import Matern
try:
    from pso_optimizer import pso_optimizer
except ImportError:
    print("ERROR: No se pudo encontrar 'pso_optimizer.py'. Asegúrate de que esté en la misma carpeta.")
    exit()

# =================================================================
# II. INTERFAZ Y MOCK 
# =================================================================

# Definición de límites para 12 variables (D=12)
BOUNDS_D12 = np.array([
    [0.0, 100.0], [0.0, 100.0], [0.0, 100.0],
    [0.0, 100.0], [0.0, 100.0], [0.0, 100.0],
    [0.0, 100.0], [0.0, 100.0], [0.0, 100.0],
    [0.0, 100.0], [0.0, 100.0], [0.0, 100.0],
])
D = 12

def objective_function_SUMO(X_parametros_sem: np.ndarray):
    """
    Definición de la Interfaz (El "Enchufe").
    El equipo de SUMO implementará esta función.
    """
    raise NotImplementedError("Esta función debe ser reemplazada por la llamada real a SUMO/TraCI.")

def mock_objective_function(X_params, delay_seconds=0.1):
    """
    Mock de prueba (Simulador del Simulador).
    """
    time.sleep(delay_seconds) # Simula simulación lenta
    costo = np.sum((np.array(X_params) - 50.0)**2) # Un óptimo en [50, 50, ...]
    ruido = np.random.normal(0, 0.5)
    return costo + ruido

# =================================================================
# III. LÓGICA DEL MOTOR GP+PSO 
# =================================================================

class GPModel:
    """Maneja el Proceso Gaussiano (GP)."""
    def __init__(self, n_dims):
        self.kernel = Matern(length_scale=1.0, nu=2.5)
        self.model = GaussianProcessRegressor(kernel=self.kernel,
                                              alpha=1e-5,
                                              n_restarts_optimizer=10,
                                              normalize_y=True)
        self.n_dims = n_dims

    def train(self, X_samples, Y_samples):
        if X_samples.ndim == 1:
            X_samples = X_samples.reshape(-1, self.n_dims)
        self.model.fit(X_samples, Y_samples)

    def predict(self, X):
        if X.ndim == 1:
            X = X.reshape(-1, self.n_dims)
        mu, std = self.model.predict(X, return_std=True)
        return mu, std

def expected_improvement(X_new, gp_model, Y_best, xi=0.01):
    """Calcula la Función de Adquisición (EI)."""
    mu, std = gp_model.predict(X_new)
    std = std.reshape(-1, 1)
    mu = mu.reshape(-1, 1)
    
    with np.errstate(divide='warn'):
        imp = Y_best - mu - xi
        Z = imp / std
        ei = imp * norm.cdf(Z) + std * norm.pdf(Z)
        ei[std == 0.0] = 0.0
    return -ei.flatten()[0]

def maximize_acquisition(gp_model, Y_best):
    """
    Usa tu PSO para encontrar el mejor punto en la Función de Adquisición.
    Cumple el objetivo "Integración de PSO".
    """
    def acquisition_wrapper(X):
        X = np.array(X).reshape(-1, D)
        return expected_improvement(X, gp_model, Y_best)
    X_next = pso_optimizer(
        func_objetivo=acquisition_wrapper,
        lb=BOUNDS_D12[:, 0],
        ub=BOUNDS_D12[:, 1],
        n_dim=D,
        n_particles=30, 
        max_iterations=50
    )
    return X_next

def initial_sampling_lhs(n_samples, n_dims, bounds):
    """Muestreo inicial para el GP."""
    space = uniform(loc=bounds[:, 0], scale=bounds[:, 1] - bounds[:, 0])
    X_samples = space.rvs(size=(n_samples, n_dims))
    return X_samples

# =================================================================
# IV. FUNCIÓN PRINCIPAL DEL MOTOR (El Ciclo de 1 Bloque)
# =================================================================

def run_mof_cycle(objective_func, limites, n_dims=12, n_initial=20, n_iter_mof=60):
    """
    Ejecuta el ciclo MOF (GP+PSO) completo para un bloque.
    """
    print(f"  [Motor GP+PSO]: Iniciando ciclo de {n_iter_mof} iteraciones...")
    
    # 1. Muestreo Inicial
    print(f"  1. Obteniendo {n_initial} muestras iniciales (LHS)...")
    X_samples = initial_sampling_lhs(n_initial, n_dims, limites)
    Y_samples = np.array([objective_func(x) for x in X_samples])
    
    X_best = X_samples[np.argmin(Y_samples)]
    Y_best = np.min(Y_samples)

    gp_model = GPModel(n_dims)

    # 2. Bucle de Optimización (GP -> EI -> PSO -> Eval)
    print("  2. Iniciando bucle de optimización (GP -> EI -> PSO -> Eval)...")
    for i in range(n_iter_mof):
        # 3. GP: Entrenar el "Adivinador Rápido"
        gp_model.train(X_samples, Y_samples)
        
        # 4. EI -> PSO: Usar el "Buscador Rápido"
        X_next = maximize_acquisition(gp_model, Y_best)
        
        # 5. Eval: Evaluar el punto en la "Simulación Lenta" (Mock o SUMO)
        Y_next = objective_func(X_next)
        
        # 6. Actualizar datos
        X_samples = np.vstack([X_samples, X_next])
        Y_samples = np.append(Y_samples, Y_next)
        
        if Y_next < Y_best:
            Y_best = Y_next
            X_best = X_next
            print(f"  Iter {i+1}/{n_iter_mof}: 🎉 ¡Mejora! Costo={Y_best:.4f}")
        else:
            print(f"  Iter {i+1}/{n_iter_mof}: . (Costo={Y_next:.4f})")

    print(f"  [Motor GP+PSO]: Ciclo finalizado.")
    return X_best, Y_best