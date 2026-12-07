# =====================================================================
#   DETECTA A TIEMPO · CUADERNO DE APRENDIZAJE
#   Textos cortos que acompañan cada momento de la interfaz.
#   Cada nota tiene: titulo, ves, porque, dilo y una pregunta probable.
#   Las palabras técnicas muestran su significado al pasar el cursor.
# =====================================================================

import datos as D
from genetico import NOMBRES_VO

DEFINICION = {
    "individuo": "Un plan completo del mes: todas las jornadas con sus nueve datos.",
    "gen": "Un dato de una jornada: sede, día, hora, duración, personal, registro, traductores, pruebas o aviso.",
    "poblacion": "El grupo de planes que compiten en cada generación.",
    "aptitud": "La calificación del plan: multiplica lo que se quiere subir y divide entre lo que se quiere bajar; cada regla rota la divide más.",
    "torneo": "Se escogen tres planes al azar y el de mejor aptitud se vuelve padre.",
    "cruza": "El hijo toma unas jornadas de un padre y otras del otro.",
    "mutacion": "Un dato cambia un poco al azar, por ejemplo una hora más o una persona menos.",
    "poda": "Después de cada generación sobreviven solo los mejores planes.",
    "generacion": "Una vuelta completa de selección, cruza, mutación y poda.",
    "riesgo": "Muertes por cáncer cervicouterino del municipio comparadas con el promedio. Mayor a 1 es más riesgo.",
}


def t(palabra, clave):
    return f'<span class="termino" data-def="{DEFINICION[clave]}">{palabra}</span>'


def pesos(v):
    return f"${v:,.0f}"


PISTA = {
    "escenario": "Cada escenario cambia los recursos del mes. El algoritmo vuelve a buscar con lo que hay.",
    "recursos": "Son las entradas del sistema: lo que la institución tiene para trabajar este mes.",
    "dias": "Toca un día para quitarlo o ponerlo. La unidad móvil solo sale los días marcados.",
    "algoritmo": "Más población y más generaciones exploran más, pero tardan más.",
}


def bienvenida(ent):
    return {
        "titulo": "Antes de evolucionar",
        "ves": (f"11 comunidades de los Altos de Chiapas. El tamaño del círculo es cuántas mujeres de 25 a 64 años viven "
                f"ahí y el anillo rojo marca {t('riesgo alto', 'riesgo')}. {ent.descripcion}"),
        "porque": (f"Hay que decidir {ent.jornadas} jornadas con 9 datos cada una. Son demasiadas combinaciones para "
                   f"probarlas todas, por eso dejamos que los planes compitan y mejoren como en la evolución."),
        "dilo": "Detecta a Tiempo decide dónde, cuándo y con qué recursos hacer cada jornada de Papanicolaou.",
        "pregunta": ("¿Por qué un algoritmo genético y no una búsqueda?",
                     "Porque no buscamos un camino, sino la mejor combinación de muchos valores a la vez. "
                     "El genético explora muchas combinaciones en paralelo y conserva lo que funciona."),
    }


def evolucion(hist, par):
    ini, fin = hist[0]["mejor"], hist[-1]["mejor"]
    return {
        "titulo": f"{par.generaciones} generaciones después",
        "ves": (f"La mejor {t('aptitud', 'aptitud')} pasó de {ini:,.4f} a {fin:,.2f}. "
                f"La línea morada es el mejor plan, la verde el promedio y la gris el peor."),
        "porque": (f"En cada {t('generación', 'generacion')} los planes se eligen por {t('torneo', 'torneo')}, "
                   f"se combinan con la {t('cruza', 'cruza')}, cambian un poco con la {t('mutación', 'mutacion')} "
                   f"y la {t('poda', 'poda')} deja solo a los mejores."),
        "dilo": "Al inicio los planes son al azar y rompen reglas. Generación tras generación sobreviven los mejores.",
        "pregunta": ("¿Cuándo se miden mejor, promedio y peor?",
                     "Después de la mutación y antes de la poda, como dicen las diapositivas. Así se ve toda la "
                     "población de esa generación, incluso los planes que luego se eliminan."),
    }


def generacion(h, total):
    ev = h["eval"]
    reglas = len(ev["reglas"])
    estado = "ya cumple todas las reglas" if not reglas else f"todavía rompe {reglas} regla" + ("s" if reglas > 1 else "")
    return {
        "titulo": f"Generación {h['gen']} de {total}",
        "ves": (f"El mejor plan de esta generación atiende a {ev['vo']['atendidas']:.0f} mujeres, cuesta "
                f"{pesos(ev['vo']['costo'])} y {estado}. Aptitud: {h['mejor']:,.3f}."),
        "porque": ("La aptitud es un producto: si una variable a maximizar vale cero o el plan rompe reglas, toda la aptitud "
                   "se hunde. Por eso los primeros planes valen casi cero y suben conforme aprenden a respetar las reglas."),
        "dilo": "Mueve la barra y verás cómo el plan va cambiando de sedes y recursos hasta estabilizarse.",
        "pregunta": ("¿Por qué la línea del mejor nunca baja?",
                     "Porque la poda conserva siempre a los mejores. A eso se le llama elitismo."),
    }


def plan(ev, nombre):
    vo = ev["vo"]
    sedes = sorted({D.NUCLEOS[j.sede][0] for j in ev["plan"]})
    return {
        "titulo": nombre,
        "ves": (f"Atiende a {vo['atendidas']:.0f} mujeres, detecta {vo['sospechosos']:.0f} casos sospechosos y cuesta "
                f"{pesos(vo['costo'])}. Sedes: {', '.join(sedes)}."),
        "porque": ("Elige sedes donde llegan mujeres de varias comunidades cercanas y de riesgo alto, empieza cuando "
                   "el personal ya llegó y termina a tiempo para que las muestras alcancen el laboratorio."),
        "dilo": f"Cada línea del mapa son mujeres que viajan de su comunidad a la sede. Más gruesa, más mujeres.",
        "pregunta": ("¿Por qué no va a Oxchuc si tiene muchas mujeres?",
                     "Porque queda a casi 50 km de la base: el personal llega más tarde, el regreso al laboratorio "
                     "es más largo y cuesta más. El algoritmo compara eso contra lo que gana en otras sedes."),
    }


def jornada(j):
    d = j.detalle
    n = D.NUCLEOS[j.sede][0]
    extra = " Hay tiempo extra." if d["extra"] > 0 else ""
    tarde = " Algunas muestras llegan tarde al laboratorio." if d["tarde"] else ""
    return {
        "titulo": f"Día {j.dia} en {n}",
        "ves": (f"Llegan {d['llegan']:.0f} mujeres y se atienden {d['atendidas']:.0f}. Cupo del personal "
                f"{d['cupo']:.0f}, cupo de registro {d['registro']:.0f}, pruebas {j.pruebas}.{extra}{tarde}"),
        "porque": ("Se atiende lo más chico entre las que llegan, el cupo del personal, el cupo de registro y las "
                   "pruebas. Lo que sobre de un lado es desperdicio y lo que falte deja mujeres sin estudio."),
        "dilo": f"Esta jornada cuesta {pesos(d['costo'])} y detecta {d['sospechosos']:.1f} casos sospechosos.",
        "pregunta": ("¿Cómo influye la hora de inicio?",
                     "Cambia cuántas mujeres llegan según la franja, si hay tiempo extra y si las muestras alcanzan "
                     "el cierre del laboratorio."),
    }


def comparacion(mejor, a_ojo):
    m, o = mejor["vo"], a_ojo["vo"]
    mas = m["atendidas"] - o["atendidas"]
    return {
        "titulo": "Contra el plan hecho a ojo",
        "ves": (f"El plan a ojo va a los municipios más poblados de 9 a 3 con lo de siempre. Atiende a "
                f"{o['atendidas']:.0f} mujeres y rompe {len(a_ojo['reglas'])} reglas. El genético atiende a "
                f"{m['atendidas']:.0f}."),
        "porque": (f"El genético atiende a {mas:.0f} mujeres más porque ajusta personal, horario y aviso a cada sede "
                   f"y cumple con visitar los municipios de riesgo alto."),
        "dilo": "Con los mismos recursos, el plan del algoritmo atiende a más mujeres en riesgo y respeta las reglas.",
        "pregunta": ("¿Hay algo en que el plan a ojo sea mejor?",
                     "Sí: cubre más comunidades y con menos distancia, porque visita más municipios distintos. Pero "
                     "deja a cientos de mujeres sin estudio y olvida municipios de riesgo alto. Es un balance de objetivos."),
    }


def comunidades():
    return {
        "titulo": "Entradas de cada comunidad",
        "ves": ("Cada comunidad tiene tres datos que el algoritmo consulta pero no puede cambiar mientras evoluciona: cuántas mujeres de "
                "25 a 64 años viven ahí, qué porcentaje habla tsotsil o tseltal y su factor de riesgo."),
        "porque": (f"Las mujeres definen cuántas pueden llegar, la lengua define cuántos traductores hacen falta y el "
                   f"{t('riesgo', 'riesgo')} multiplica los casos sospechosos. Si una comunidad pasa de 2, el plan "
                   f"está obligado a darle una jornada."),
        "dilo": "La base de conocimiento de datos.py no se modifica; aquí cambio una copia como entrada y el algoritmo vuelve a planear.",
        "pregunta": ("¿De dónde salen estos datos en la vida real?",
                     "Las mujeres y la lengua del Censo 2020 del INEGI. El riesgo, de las muertes por cáncer "
                     "cervicouterino por municipio, también del INEGI, comparadas con el promedio de Chiapas."),
    }


GLOSA_GENES = [("sede", "Sede"), ("dia", "Día"), ("hora", "Hora"), ("duracion", "Horas"), ("personal", "Toma"),
               ("registro", "Registro"), ("traductores", "Traductores"), ("pruebas", "Pruebas"), ("aviso", "Aviso")]
