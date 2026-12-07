# =====================================================================
#   DETECTA A TIEMPO · MODELO Y ALGORITMO GENÉTICO
#
#   Individuo   -> un plan completo del mes: una lista de jornadas
#   Gen         -> cada dato de una jornada: sede, día, hora de inicio,
#                  duración, personal, registro, traductores, pruebas
#                  y días de aviso
#   Aptitud     -> producto de las variables a optimizar; las que se
#                  minimizan pasan como inversos 1 / (1 + O)
#
#   Ciclo de cada generación, igual que en las diapositivas:
#     selección por torneo -> cruza -> mutación -> se mide mejor,
#     promedio y peor -> poda: sobreviven los mejores
# =====================================================================

import random
from dataclasses import dataclass, field

import datos as D

# ---------------------------------------------------------------------
# Genes: nombre, mínimo, máximo y paso
# ---------------------------------------------------------------------
GENES = ["sede", "dia", "hora", "duracion", "personal", "registro", "traductores", "pruebas", "aviso"]


# ---------------------------------------------------------------------
# Restricciones expresadas como conjuntos
#   Sedes        S = {11 cabeceras de NUCLEOS}                    (extensivo)
#   Días         D = {d en 1..30 : d es día hábil de la unidad}   (intensivo)
#   Hora         H = {7.0, 7.5, ..., 15.0}                        (intensivo)
#   Duración     T = {2.0, 2.5, ..., 8.0}                         (intensivo)
#   Personal     P = {1, ..., personal}, Registro R = {1, ..., registro}
#   Traductores  U = {0, ..., traductores}, Pruebas K = {0, 10, ..., 400}
#   Aviso        A = {1, ..., 10}
#   Reglas que se castigan en la aptitud:
#     h >= 7 + viaje,  h + t <= 18,  un día por jornada,
#     costo <= presupuesto,  suma de pruebas <= almacén,
#     todo municipio con riesgo > 2 recibe al menos una jornada
# ---------------------------------------------------------------------
def limites(ent):
    """Rango de cada gen según las entradas: los conjuntos de arriba como (mínimo, máximo, paso)."""
    return {
        "sede": (0, len(D.SEDES) - 1, 1),
        "dia": (0, len(ent.dias) - 1, 1),
        "hora": (7.0, 15.0, 0.5),
        "duracion": (2.0, 8.0, 0.5),
        "personal": (1, max(1, ent.personal), 1),
        "registro": (1, max(1, ent.registro), 1),
        "traductores": (0, ent.traductores, 1),
        "pruebas": (0, 400, 10),
        "aviso": (1, 10, 1),
    }


# ---------------------------------------------------------------------
# Aptitud como PRODUCTO de las variables a optimizar (diapositiva 9):
#   las que se maximizan multiplican, las que se minimizan pasan como
#   inversos 1 / (1 + O) para que nunca haya división entre cero.
#   Cada variable se lleva a una escala parecida para que ninguna domine.
# ---------------------------------------------------------------------
MAXIMIZAR = ["atendidas", "sospechosos", "nucleos"]
MINIMIZAR = ["sin_estudio", "costo", "horas_sin", "sobrantes", "sin_lengua", "distancia", "dias_resultado"]
ESCALA = {                  # O se divide entre esta cantidad antes de usarse
    "atendidas": 100,       # cientos de mujeres
    "sospechosos": 10,      # decenas de casos
    "nucleos": 1,           # comunidades
    "sin_estudio": 1000,    # miles de mujeres, llega a pasar de 2000
    "costo": 10000,         # decenas de miles de pesos
    "horas_sin": 10,        # decenas de horas
    "sobrantes": 100,       # cientos de pruebas
    "sin_lengua": 1000,     # miles de mujeres, puede llegar a 1000
    "distancia": 10,        # decenas de km
    "dias_resultado": 1,    # días de espera arriba de los 15 del laboratorio
}
BASE_DIAS = 15              # el laboratorio siempre tarda 15 días, solo cuenta lo que pase de ahí
CASTIGO = 1                 # cada regla rota suma 1 al castigo, más lo que se pase
FACTOR_CASTIGO = 10         # el castigo pasa como inverso 1 / (1 + 10 * castigo)


def valor_escalado(k, vo):
    v = vo[k] - BASE_DIAS if k == "dias_resultado" else vo[k]
    return max(0.0, v) / ESCALA[k]


def funcion_aptitud(vo, castigo):
    """Aptitud = O1 x O2 x O3 x 1/(1+O4) x ... x 1/(1+O10) x 1/(1+10 castigo)."""
    aptitud = 1.0
    for k in MAXIMIZAR:
        aptitud *= valor_escalado(k, vo)
    for k in MINIMIZAR:
        aptitud *= 1 / (1 + valor_escalado(k, vo))
    return aptitud / (1 + FACTOR_CASTIGO * castigo)


NOMBRES_VO = {
    "atendidas": "Mujeres atendidas", "sin_estudio": "Mujeres sin estudio",
    "sospechosos": "Casos sospechosos", "costo": "Costo total", "horas_sin": "Horas sin pacientes",
    "sobrantes": "Pruebas sobrantes", "sin_lengua": "Sin explicación en su lengua",
    "nucleos": "Núcleos cubiertos", "distancia": "Distancia promedio", "dias_resultado": "Días para el resultado",
}


def _factor(tabla, valor):
    for tope, f in tabla:
        if valor <= tope:
            return f
    return tabla[-1][1]


def factor_franja(inicio, horas):
    """Promedio del factor de participación en cada media hora de la jornada."""
    total, n, t = 0.0, 0, inicio
    while t < inicio + horas - 1e-9:
        f = next((f for a, b, f in D.FACTOR_FRANJA if a <= t < b), 0.4)
        total, n, t = total + f, n + 1, t + 0.5
    return total / n if n else 0


# ---------------------------------------------------------------------
# Decodificar: de números a una jornada que se entiende
# ---------------------------------------------------------------------
@dataclass
class Jornada:
    sede: str
    dia: int
    hora: float
    duracion: float
    personal: int
    registro: int
    traductores: int
    pruebas: int
    aviso: int
    detalle: dict = field(default_factory=dict)


def decodificar(individuo, ent):
    return [Jornada(D.SEDES[int(g[0])], ent.dias[int(g[1])], g[2], g[3], int(g[4]), int(g[5]), int(g[6]),
                    int(g[7]), int(g[8])) for g in individuo]


# ---------------------------------------------------------------------
# Evaluar un plan: calcula las 10 variables a optimizar y la aptitud
# ---------------------------------------------------------------------
def evaluar(individuo, ent):
    plan = sorted(decodificar(individuo, ent), key=lambda j: (j.dia, j.hora))
    com = ent.comunidades
    pendientes = {n: com[n]["mujeres"] * D.PARTICIPACION_BASE for n in D.NUCLEOS}
    vo = {k: 0.0 for k in NOMBRES_VO}
    km_mujer = dias_mujer = 0.0
    cubiertos, reglas, dias_usados = set(), [], set()
    castigo = 0.0

    for j in plan:
        km_base = D.DIST[D.BASE][j.sede]
        viaje = km_base / D.VELOCIDAD
        fin = j.hora + j.duracion

        # Reglas de horario y de la unidad móvil
        if j.hora < D.SALIDA + viaje - 1e-9:
            reglas.append(f"Día {j.dia}: la jornada empieza antes de que el personal llegue a {D.NUCLEOS[j.sede][0]}")
            castigo += CASTIGO + (D.SALIDA + viaje - j.hora)
        if fin > D.FIN_PERMITIDO + 1e-9:
            reglas.append(f"Día {j.dia}: la jornada termina después de las 18:00")
            castigo += CASTIGO + (fin - D.FIN_PERMITIDO)
        if j.dia in dias_usados:
            reglas.append(f"Día {j.dia}: la unidad móvil tiene dos jornadas el mismo día")
            castigo += CASTIGO
        dias_usados.add(j.dia)

        # Mujeres que llegan de cada núcleo
        ff = factor_franja(j.hora, j.duracion)
        fa = _factor(D.FACTOR_AVISO, j.aviso)
        llegan = {}
        for n in D.NUCLEOS:
            fd = _factor(D.FACTOR_DISTANCIA, D.DIST[n][j.sede])
            llegan[n] = min(pendientes[n], pendientes[n] * fd * ff * fa) if fd > 0 else 0.0
        total = sum(llegan.values())

        cupo_estudios = j.personal * D.ESTUDIOS_POR_HORA * j.duracion
        cupo_registro = j.registro * D.REGISTROS_POR_HORA * j.duracion
        atendidas = min(total, cupo_estudios, cupo_registro, j.pruebas)
        proporcion = atendidas / total if total else 0
        at_n = {n: llegan[n] * proporcion for n in D.NUCLEOS}

        # Laboratorio: las muestras tomadas después de la hora límite esperan un día más
        limite = D.CIERRE_LABORATORIO - viaje
        tarde = 0 if fin <= limite else min(1.0, (fin - limite) / j.duracion)
        dias = D.DIAS_RESULTADO + tarde

        # Costo
        horas_pagadas = j.duracion + 2 * viaje
        extra = max(0.0, (fin + viaje) - D.SALIDA - D.JORNADA_LABORAL)
        normales = horas_pagadas - extra
        pago_hora = j.personal * D.PAGO_TOMA + j.registro * D.PAGO_REGISTRO + j.traductores * D.PAGO_TRADUCTOR
        costo = pago_hora * (normales + 2 * extra) + 2 * km_base * D.COSTO_KM + j.pruebas * D.COSTO_PRUEBA

        hablantes = sum(at_n[n] * com[n]["lengua"] / 100 for n in D.NUCLEOS)
        sin_lengua = max(0.0, hablantes - j.traductores * D.TRADUCE_POR_HORA * j.duracion)
        sospechosos = sum(at_n[n] * D.PORC_SOSPECHOSOS * com[n]["riesgo"] for n in D.NUCLEOS)

        for n in D.NUCLEOS:
            pendientes[n] -= at_n[n]
            if at_n[n] >= 1:          # cubierto solo si al menos una mujer de ahí fue atendida
                cubiertos.add(n)
            km_mujer += at_n[n] * D.DIST[n][j.sede]
            dias_mujer += at_n[n] * dias

        j.detalle = {"llegan": total, "atendidas": atendidas, "cupo": cupo_estudios, "registro": cupo_registro,
                     "costo": costo, "sospechosos": sospechosos, "tarde": tarde > 0, "extra": extra,
                     "por_nucleo": {n: llegan[n] for n in D.NUCLEOS if llegan[n] >= 1}, "km_base": km_base}

        vo["atendidas"] += atendidas
        vo["sin_estudio"] += total - atendidas
        vo["sospechosos"] += sospechosos
        vo["costo"] += costo
        vo["horas_sin"] += max(0.0, cupo_estudios - total) / D.ESTUDIOS_POR_HORA
        vo["sobrantes"] += max(0, j.pruebas - atendidas)
        vo["sin_lengua"] += sin_lengua

    vo["nucleos"] = len(cubiertos)
    vo["distancia"] = km_mujer / vo["atendidas"] if vo["atendidas"] else 0
    vo["dias_resultado"] = dias_mujer / vo["atendidas"] if vo["atendidas"] else 0

    # Reglas del mes
    if vo["costo"] > ent.presupuesto:
        reglas.append(f"El costo de ${vo['costo']:,.0f} pasa del presupuesto de ${ent.presupuesto:,.0f}")
        castigo += CASTIGO + (vo["costo"] - ent.presupuesto) / 1000
    usadas = sum(j.pruebas for j in plan)
    if usadas > ent.pruebas:
        reglas.append(f"Se llevan {usadas} pruebas y en el almacén hay {ent.pruebas}")
        castigo += CASTIGO + (usadas - ent.pruebas) / 10
    sedes = {j.sede for j in plan}
    for n, d in D.NUCLEOS.items():
        if com[n]["riesgo"] > D.RIESGO_ALTO and n not in sedes:
            reglas.append(f"{d[0]} tiene riesgo alto y no recibe jornada")
            castigo += CASTIGO

    aptitud = funcion_aptitud(vo, castigo)
    return {"aptitud": aptitud, "vo": vo, "plan": plan, "reglas": reglas}


# ---------------------------------------------------------------------
# Operadores genéticos
# ---------------------------------------------------------------------
def gen_al_azar(nombre, lim, rng):
    a, b, paso = lim[nombre]
    pasos = int(round((b - a) / paso))
    return a + paso * rng.randint(0, pasos)


def individuo_al_azar(ent, rng):
    """Inicialización: cada jornada recibe genes al azar dentro de su rango.
    Los días se reparten sin repetir para que el plan empiece con la unidad en un solo lugar por día."""
    lim = limites(ent)
    ind = [[gen_al_azar(g, lim, rng) for g in GENES] for _ in range(ent.jornadas)]
    if len(ent.dias) >= ent.jornadas:
        for jornada, dia in zip(ind, sorted(rng.sample(range(len(ent.dias)), ent.jornadas))):
            jornada[1] = dia
    return ind


def inicializar(ent, rng, n):
    """Población inicial de n planes al azar, ya evaluados."""
    return [(ind, evaluar(ind, ent)) for ind in (individuo_al_azar(ent, rng) for _ in range(n))]


# ---------------- Generación de parejas ----------------
def torneo(poblacion, rng, k=3):
    """Se escogen k individuos al azar y gana el de mejor aptitud."""
    return max(rng.sample(poblacion, k), key=lambda x: x[1]["aptitud"])[0]


def elegir_pareja(poblacion, rng, par):
    """Torneo: dos torneos independientes. Aleatoria: dos individuos cualesquiera."""
    if par.parejas == "aleatoria":
        return rng.choice(poblacion)[0], rng.choice(poblacion)[0]
    return torneo(poblacion, rng, par.torneo), torneo(poblacion, rng, par.torneo)


# ---------------- Cruza ----------------
def cruza_uniforme(padre, madre, rng):
    """Cruza uniforme por jornada: cada jornada del hijo viene de un padre o del otro."""
    hijo1, hijo2 = [], []
    for a, b in zip(padre, madre):
        if rng.random() < 0.5:
            hijo1.append(list(a)); hijo2.append(list(b))
        else:
            hijo1.append(list(b)); hijo2.append(list(a))
    return hijo1, hijo2


def cruza_un_punto(padre, madre, rng):
    """Cruza en un punto: se corta la lista de jornadas en un lugar y se intercambian las colas."""
    corte = rng.randint(1, len(padre) - 1) if len(padre) > 1 else 1
    return ([list(j) for j in padre[:corte] + madre[corte:]],
            [list(j) for j in madre[:corte] + padre[corte:]])


def cruza(padre, madre, rng, estrategia="uniforme"):
    return cruza_un_punto(padre, madre, rng) if estrategia == "un punto" else cruza_uniforme(padre, madre, rng)


# ---------------- Mutación ----------------
def mutar(individuo, ent, rng, prob, estrategia="pasos"):
    """Pasos: el gen sube o baja de uno a tres pasos. Reinicio: el gen toma un valor nuevo al azar.
    La sede y el día siempre se reinician, porque no tienen orden."""
    lim = limites(ent)
    for jornada in individuo:
        for i, nombre in enumerate(GENES):
            if rng.random() < prob:
                a, b, paso = lim[nombre]
                if nombre in ("sede", "dia") or estrategia == "reinicio":
                    jornada[i] = gen_al_azar(nombre, lim, rng)
                else:
                    nuevo = jornada[i] + paso * rng.choice([-3, -2, -1, 1, 2, 3])
                    jornada[i] = min(b, max(a, round(nuevo / paso) * paso))
    return individuo


# ---------------- Poda ----------------
def podar(todos, ent, rng, par):
    """Mejores: sobreviven los mejores sin repetir planes idénticos.
    Elitista con diversidad: sobreviven los 2 mejores y el resto se elige por torneo entre los demás."""
    todos = sorted(todos, key=lambda x: -x[1]["aptitud"])
    vistos, unicos = set(), []
    for ind, ev in todos:
        if str(ind) not in vistos:
            vistos.add(str(ind))
            unicos.append((ind, ev))
    if par.poda == "elitista":
        nueva, resto = unicos[:2], unicos[2:]
        while len(nueva) < par.poblacion and resto:
            k = min(par.torneo, len(resto))
            ganador = max(rng.sample(resto, k), key=lambda x: x[1]["aptitud"])
            resto.remove(ganador)
            nueva.append(ganador)
    else:
        nueva = unicos[:par.poblacion]
    while len(nueva) < par.poblacion:
        ind = individuo_al_azar(ent, rng)
        nueva.append((ind, evaluar(ind, ent)))
    return nueva


def plan_a_ojo(ent):
    """Lo que se hace hoy: ir a los municipios más poblados, de 9 a 3, con lo de siempre."""
    lim = limites(ent)
    orden = sorted(range(len(D.SEDES)), key=lambda i: -ent.comunidades[D.SEDES[i]]["mujeres"])
    ind = []
    for k in range(ent.jornadas):
        ind.append([orden[k % len(orden)], min(k, lim["dia"][1]), 9.0, 6.0, min(2, ent.personal), 1,
                    0, min(100, ent.pruebas // max(1, ent.jornadas) // 10 * 10), 3])
    return ind


# ---------------------------------------------------------------------
# El algoritmo genético
# ---------------------------------------------------------------------
@dataclass
class Parametros:
    poblacion: int = 70
    generaciones: int = 150
    prob_cruza: float = 0.85
    prob_mutacion: float = 0.06
    torneo: int = 3
    semilla: int = 243790
    parejas: str = "torneo"       # torneo o aleatoria
    cruza: str = "uniforme"       # uniforme o un punto
    mutacion: str = "pasos"       # pasos o reinicio
    poda: str = "mejores"         # mejores o elitista


ESTRATEGIAS = {
    "parejas": {"torneo": "Torneo de 3", "aleatoria": "Aleatoria"},
    "cruza": {"uniforme": "Uniforme por jornada", "un punto": "Un punto"},
    "mutacion": {"pasos": "Pasos pequeños", "reinicio": "Reinicio del gen"},
    "poda": {"mejores": "Los mejores sin repetir", "elitista": "Elitista con diversidad"},
}


def evolucionar(ent, par=Parametros(), avance=None):
    """Regresa la historia por generación y los 3 mejores planes distintos."""
    rng = random.Random(par.semilla)
    poblacion = inicializar(ent, rng, par.poblacion)
    historia = []

    for gen in range(1, par.generaciones + 1):
        hijos = []
        while len(hijos) < par.poblacion:
            p1, p2 = elegir_pareja(poblacion, rng, par)
            if rng.random() < par.prob_cruza:
                h1, h2 = cruza(p1, p2, rng, par.cruza)
            else:
                h1, h2 = [list(j) for j in p1], [list(j) for j in p2]
            hijos += [mutar(h1, ent, rng, par.prob_mutacion, par.mutacion),
                      mutar(h2, ent, rng, par.prob_mutacion, par.mutacion)]
        hijos = [(h, evaluar(h, ent)) for h in hijos[:par.poblacion]]

        # Se mide después de la mutación y antes de la poda
        todos = poblacion + hijos
        aptitudes = [e["aptitud"] for _, e in todos]
        mejor = max(todos, key=lambda x: x[1]["aptitud"])
        historia.append({"gen": gen, "mejor": max(aptitudes), "promedio": sum(aptitudes) / len(aptitudes),
                         "peor": min(aptitudes), "individuo": [list(j) for j in mejor[0]], "eval": mejor[1]})

        poblacion = podar(todos, ent, rng, par)
        if avance:
            avance(gen)

    mejores = _tres_distintos(poblacion)
    return {"historia": historia, "mejores": mejores, "a_ojo": evaluar(plan_a_ojo(ent), ent)}


def _tres_distintos(poblacion):
    """Los 3 mejores planes que no tengan las mismas sedes en los mismos días."""
    elegidos, firmas = [], set()
    for ind, ev in sorted(poblacion, key=lambda x: -x[1]["aptitud"]):
        firma = tuple(sorted((j.dia, j.sede) for j in ev["plan"]))
        if firma not in firmas:
            firmas.add(firma)
            elegidos.append((ind, ev))
        if len(elegidos) == 3:
            break
    return elegidos
