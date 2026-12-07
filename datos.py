# =====================================================================
#   DETECTA A TIEMPO · BASE DE CONOCIMIENTO
#   Todo lo que el algoritmo genético consulta pero no puede cambiar.
#
#   IMPORTANTE: los números de mujeres, porcentajes de lengua indígena,
#   factores de riesgo y kilómetros son APROXIMADOS para la demostración.
#   Para un uso real se reemplazan con:
#     - Censo de Población y Vivienda 2020, INEGI: mujeres de 25 a 64 años
#       y hablantes de lengua indígena por municipio.
#     - Estadísticas de Defunciones Registradas, INEGI: muertes por
#       cáncer cervicouterino por municipio, para el factor de riesgo.
#     - Distancias por carretera de un servicio de mapas.
#   La edad de 25 a 64 años es la que indica la NOM-014-SSA2-1994.
# =====================================================================

from dataclasses import dataclass, field

# ---------------------------------------------------------------------
# Núcleos de población: cabeceras municipales de los Altos de Chiapas
# clave: (nombre, mujeres de 25 a 64 años, % lengua indígena, lengua,
#         factor de riesgo, posición x y solo para dibujar)
# ---------------------------------------------------------------------
NUCLEOS = {
    "CHAM": ("San Juan Chamula", 15000, 99, "tsotsil", 2.4, (352, 196)),
    "ZINA": ("Zinacantán", 9000, 99, "tsotsil", 1.8, (262, 248)),
    "LARR": ("San Andrés Larráinzar", 5500, 99, "tsotsil", 2.1, (300, 104)),
    "MITO": ("Mitontic", 3000, 99, "tsotsil", 2.6, (420, 120)),
    "CHEN": ("Chenalhó", 10000, 98, "tsotsil", 1.6, (500, 70)),
    "TENE": ("Tenejapa", 11000, 99, "tseltal", 1.9, (520, 176)),
    "HUIX": ("Huixtán", 6000, 85, "tsotsil", 1.2, (560, 262)),
    "OXCH": ("Oxchuc", 15000, 99, "tseltal", 1.4, (676, 214)),
    "CHAN": ("Chanal", 3500, 99, "tseltal", 2.2, (652, 324)),
    "TEOP": ("Teopisca", 9500, 40, "tseltal", 0.9, (432, 388)),
    "AMAT": ("Amatenango del Valle", 2500, 80, "tseltal", 1.1, (528, 440)),
}

# San Cristóbal de las Casas es la base: de ahí sale la unidad móvil y ahí
# está el laboratorio que procesa las muestras.
BASE = "SCLC"
NOMBRE_BASE = "San Cristóbal de las Casas"
POS_BASE = (400, 290)

# Carreteras aproximadas en kilómetros
TRAMOS = [
    ("SCLC", "CHAM", 10), ("SCLC", "ZINA", 11), ("CHAM", "ZINA", 14), ("CHAM", "LARR", 18),
    ("CHAM", "MITO", 21), ("MITO", "CHEN", 9), ("SCLC", "TENE", 28), ("TENE", "CHEN", 34),
    ("SCLC", "HUIX", 32), ("HUIX", "CHAN", 16), ("HUIX", "OXCH", 17), ("OXCH", "CHAN", 22),
    ("SCLC", "TEOP", 32), ("TEOP", "AMAT", 7),
]

# ---------------------------------------------------------------------
# Participación de la población: según registros de jornadas anteriores
# ---------------------------------------------------------------------
PARTICIPACION_BASE = 0.03          # de cada 100 mujeres, 3 irían si la jornada está en su puerta

FACTOR_DISTANCIA = [(5, 1.0), (15, 0.6), (30, 0.3), (9999, 0.0)]       # hasta km -> factor
FACTOR_FRANJA = [(7, 9, 0.6), (9, 13, 1.0), (13, 15, 0.5), (15, 18, 0.8)]  # de, a, factor
FACTOR_AVISO = [(2, 0.7), (6, 1.0), (99, 1.2)]                           # hasta días -> factor

# ---------------------------------------------------------------------
# Datos del servicio
# ---------------------------------------------------------------------
ESTUDIOS_POR_HORA = 6        # Papanicolaou que toma una persona en una hora
REGISTROS_POR_HORA = 15      # mujeres que registra una persona en una hora
TRADUCE_POR_HORA = 8         # mujeres que atiende un traductor en una hora
COSTO_PRUEBA = 25            # pesos por prueba
PAGO_TOMA, PAGO_REGISTRO, PAGO_TRADUCTOR = 120, 90, 100   # pesos por hora
COSTO_KM = 12                # pesos por km de la unidad móvil, ida y vuelta
VELOCIDAD = 40               # km por hora en la sierra
SALIDA = 7.0                 # hora de salida de la base
JORNADA_LABORAL = 8.0        # horas normales; después se paga doble
FIN_PERMITIDO = 18.0         # ninguna jornada termina después
CIERRE_LABORATORIO = 16.0    # el laboratorio recibe muestras hasta esta hora
DIAS_RESULTADO = 15          # días que tarda el laboratorio en dar el resultado
PORC_SOSPECHOSOS = 0.04      # 4 de cada 100 estudios salen sospechosos, ejemplo a revisar con especialista
RIESGO_ALTO = 2.0            # municipios con factor mayor deben tener al menos una jornada


# ---------------------------------------------------------------------
# Entradas del sistema
# ---------------------------------------------------------------------
def comunidades_base():
    """Valores originales de mujeres, porcentaje de lengua indígena y factor de riesgo."""
    return {k: {"mujeres": v[1], "lengua": v[2], "riesgo": v[4]} for k, v in NUCLEOS.items()}


@dataclass
class Entradas:
    nombre: str
    descripcion: str
    jornadas: int = 8
    presupuesto: float = 80000
    personal: int = 4             # personas disponibles para tomar el Papanicolaou
    registro: int = 2             # personas de registro disponibles
    traductores: int = 2
    pruebas: int = 900            # pruebas en el almacén
    dias: list = field(default_factory=lambda: [d for d in range(1, 31) if d % 7 not in (0, 6)])
    # Entrada por comunidad: es una COPIA de la base de conocimiento, la base de NUCLEOS nunca se modifica
    comunidades: dict = field(default_factory=lambda: comunidades_base())


ESCENARIOS = [
    Entradas("1. Mes normal", "Ocho jornadas con presupuesto completo y el personal de siempre."),
    Entradas("2. Pocas manos", "El mismo mes pero solo con 2 personas para el Papanicolaou y 1 de registro.",
             personal=2, registro=1, traductores=1),
    Entradas("3. Presupuesto recortado", "El presupuesto baja a la mitad y hay menos pruebas en el almacén.",
             presupuesto=40000, pruebas=500, jornadas=6),
]


# ---------------------------------------------------------------------
# Distancias mínimas con Dijkstra, una sola vez
# ---------------------------------------------------------------------
def _distancias():
    import heapq
    lugares = [BASE] + list(NUCLEOS)
    vecinos = {l: [] for l in lugares}
    for a, b, km in TRAMOS:
        vecinos[a].append((b, km))
        vecinos[b].append((a, km))
    dist = {}
    for origen in lugares:
        d = {origen: 0}
        fila = [(0, origen)]
        while fila:
            k, l = heapq.heappop(fila)
            if k > d.get(l, 1e9):
                continue
            for v, km in vecinos[l]:
                if k + km < d.get(v, 1e9):
                    d[v] = k + km
                    heapq.heappush(fila, (k + km, v))
        dist[origen] = d
    return dist


DIST = _distancias()
SEDES = list(NUCLEOS)        # cualquier cabecera puede ser sede
