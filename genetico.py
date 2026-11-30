# =====================================================================
#   DETECTA A TIEMPO · MODELO Y ALGORITMO GENÉTICO
#
#   Individuo   -> un plan completo del mes: una lista de jornadas
#   Gen         -> cada dato de una jornada: sede, día, hora de inicio,
#                  duración, personal, registro, traductores, pruebas
#                  y días de aviso
#   Aptitud     -> puntos que suman lo bueno y restan lo malo del plan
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


def limites(ent):
    """Rango de cada gen según las entradas."""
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
# Pesos de la aptitud: cuántos puntos vale cada variable a optimizar
# ---------------------------------------------------------------------
PESOS = {
    "atendidas": 10,        # cada mujer atendida suma
    "sospechosos": 80,      # cada caso sospechoso detectado suma
    "sin_estudio": -6,      # cada mujer que se regresa sin estudio resta
    "costo": -0.02,         # cada peso gastado resta un poco
    "horas_sin": -15,       # cada hora del personal sin pacientes resta
    "sobrantes": -1,        # cada prueba sobrante resta
    "sin_lengua": -4,       # cada mujer sin explicación en su lengua resta
    "nucleos": 40,          # cada comunidad cubierta suma
    "distancia": -6,        # cada km promedio de recorrido resta
    "dias_resultado": -10,  # cada día promedio de espera del resultado resta
}
CASTIGO = 2000              # por cada regla rota, más lo que se pase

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
            castigo += CASTIGO + 2000 * (D.SALIDA + viaje - j.hora)
        if fin > D.FIN_PERMITIDO + 1e-9:
            reglas.append(f"Día {j.dia}: la jornada termina después de las 18:00")
            castigo += CASTIGO + 2000 * (fin - D.FIN_PERMITIDO)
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
            if llegan[n] >= 1:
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
        castigo += CASTIGO + 1.0 * (vo["costo"] - ent.presupuesto)
    usadas = sum(j.pruebas for j in plan)
    if usadas > ent.pruebas:
        reglas.append(f"Se llevan {usadas} pruebas y en el almacén hay {ent.pruebas}")
        castigo += CASTIGO + 40 * (usadas - ent.pruebas)
    sedes = {j.sede for j in plan}
    for n, d in D.NUCLEOS.items():
        if com[n]["riesgo"] > D.RIESGO_ALTO and n not in sedes:
            reglas.append(f"{d[0]} tiene riesgo alto y no recibe jornada")
            castigo += CASTIGO

    aptitud = sum(PESOS[k] * vo[k] for k in PESOS) - castigo
    return {"aptitud": aptitud, "vo": vo, "plan": plan, "reglas": reglas}


# ---------------------------------------------------------------------
# Operadores genéticos
# ---------------------------------------------------------------------
def gen_al_azar(nombre, lim, rng):
    a, b, paso = lim[nombre]
    pasos = int(round((b - a) / paso))
    return a + paso * rng.randint(0, pasos)


def individuo_al_azar(ent, rng):
    lim = limites(ent)
    return [[gen_al_azar(g, lim, rng) for g in GENES] for _ in range(ent.jornadas)]


def torneo(poblacion, rng, k=3):
    """Se escogen k individuos al azar y gana el de mejor aptitud."""
    return max(rng.sample(poblacion, k), key=lambda x: x[1]["aptitud"])[0]


def cruza(padre, madre, rng):
    """Cruza uniforme por jornada: cada jornada del hijo viene de un padre o del otro."""
    hijo1, hijo2 = [], []
    for a, b in zip(padre, madre):
        if rng.random() < 0.5:
            hijo1.append(list(a)); hijo2.append(list(b))
        else:
            hijo1.append(list(b)); hijo2.append(list(a))
    return hijo1, hijo2


def mutar(individuo, ent, rng, prob):
    """Cada gen puede cambiar un poco: sube o baja de uno a tres pasos, o cambia de sede o día."""
    lim = limites(ent)
    for jornada in individuo:
        for i, nombre in enumerate(GENES):
            if rng.random() < prob:
                a, b, paso = lim[nombre]
                if nombre in ("sede", "dia"):
                    jornada[i] = gen_al_azar(nombre, lim, rng)
                else:
                    nuevo = jornada[i] + paso * rng.choice([-3, -2, -1, 1, 2, 3])
                    jornada[i] = min(b, max(a, round(nuevo / paso) * paso))
    return individuo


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


def evolucionar(ent, par=Parametros(), avance=None):
    """Regresa la historia por generación y los 3 mejores planes distintos."""
    rng = random.Random(par.semilla)
    poblacion = [(ind, evaluar(ind, ent)) for ind in (individuo_al_azar(ent, rng) for _ in range(par.poblacion))]
    historia = []

    for gen in range(1, par.generaciones + 1):
        hijos = []
        while len(hijos) < par.poblacion:
            p1, p2 = torneo(poblacion, rng, par.torneo), torneo(poblacion, rng, par.torneo)
            if rng.random() < par.prob_cruza:
                h1, h2 = cruza(p1, p2, rng)
            else:
                h1, h2 = [list(j) for j in p1], [list(j) for j in p2]
            hijos += [mutar(h1, ent, rng, par.prob_mutacion), mutar(h2, ent, rng, par.prob_mutacion)]
        hijos = [(h, evaluar(h, ent)) for h in hijos[:par.poblacion]]

        # Se mide después de la mutación y antes de la poda
        todos = poblacion + hijos
        aptitudes = [e["aptitud"] for _, e in todos]
        mejor = max(todos, key=lambda x: x[1]["aptitud"])
        historia.append({"gen": gen, "mejor": max(aptitudes), "promedio": sum(aptitudes) / len(aptitudes),
                         "peor": min(aptitudes), "individuo": [list(j) for j in mejor[0]], "eval": mejor[1]})

        # Poda: sobreviven los mejores, sin repetir planes idénticos
        todos.sort(key=lambda x: -x[1]["aptitud"])
        vistos, nueva = set(), []
        for ind, ev in todos:
            clave = str(ind)
            if clave not in vistos:
                vistos.add(clave)
                nueva.append((ind, ev))
            if len(nueva) == par.poblacion:
                break
        while len(nueva) < par.poblacion:
            ind = individuo_al_azar(ent, rng)
            nueva.append((ind, evaluar(ind, ent)))
        poblacion = nueva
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
