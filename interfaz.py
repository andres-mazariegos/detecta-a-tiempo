# =====================================================================
#   DETECTA A TIEMPO · INTERFAZ DE APRENDIZAJE
#   Hecha con NiceGUI: se abre en el navegador.
#
#   Izquierda -> entradas del sistema y parámetros del algoritmo
#   Centro    -> evolución de la aptitud, mapa de los Altos, mejores planes
#   Derecha   -> cuaderno que explica lo que está pasando
#
#   El modelo y el algoritmo viven en genetico.py, los datos en datos.py
#   y los textos en aprendizaje.py. Este archivo solo pide datos y dibuja.
#
#   Instalar:  pip install -r requirements.txt
#   Ejecutar:  python interfaz.py   y se abre http://localhost:8081
# =====================================================================

import copy
import math
from pathlib import Path

from nicegui import app, run, ui

import aprendizaje as ap
import datos as D
import genetico as G

CARPETA = Path(__file__).parent / "static"
app.add_static_files("/fuentes", CARPETA / "fuentes")

MANTA, HOJA, LANA, GRIS, LINEA = "#F3EFE6", "#FBF9F4", "#1E1B18", "#756E66", "#DCD5C9"
VIOLETA, VIOLETA_CLARO, MILPA, MILPA_CLARO, GRANA = "#5E3A6E", "#ECE3EF", "#56723F", "#E4EBDC", "#A3243B"
MAYOR_ES_MEJOR = {"atendidas", "sospechosos", "nucleos"}
CORTO = {"CHAM": "Chamula", "ZINA": "Zinacantán", "LARR": "Larráinzar", "MITO": "Mitontic", "CHEN": "Chenalhó",
         "TENE": "Tenejapa", "HUIX": "Huixtán", "OXCH": "Oxchuc", "CHAN": "Chanal", "TEOP": "Teopisca",
         "AMAT": "Amatenango"}


# ---------------------------------------------------------------------
# Dibujos en SVG
# ---------------------------------------------------------------------

def franja_textil():
    """Franja de rombos inspirada en los bordados de los Altos."""
    return ('<svg class="dt-franja" viewBox="0 0 1400 18" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">'
            '<defs><pattern id="rombo" width="36" height="18" patternUnits="userSpaceOnUse">'
            f'<path d="M0 9 L9 0 L18 9 L9 18 Z" fill="{VIOLETA}"/>'
            f'<path d="M18 9 L27 0 L36 9 L27 18 Z" fill="{MILPA}"/>'
            f'<path d="M6 9 L9 6 L12 9 L9 12 Z" fill="{MANTA}"/>'
            f'<path d="M24 9 L27 6 L30 9 L27 12 Z" fill="{GRANA}"/></pattern></defs>'
            '<rect width="1400" height="18" fill="url(#rombo)"/></svg>')


def grafica(historia, gen_sel):
    """Evolución de la aptitud: mejor, promedio y peor por generación."""
    W, H, L, R, T, B = 760, 250, 64, 14, 14, 34
    n = len(historia)
    mejor = [h["mejor"] for h in historia]
    prom = [h["promedio"] for h in historia]
    peor = [h["peor"] for h in historia]
    ymax = max(mejor)
    ymin = 0.0
    rango = (ymax - ymin) or 1
    ymax += rango * 0.06

    def X(i):
        return L + (W - L - R) * (i / max(1, n - 1))

    def Y(v):
        v = max(ymin, min(ymax, v))
        return T + (H - T - B) * (1 - (v - ymin) / (ymax - ymin))

    s = [f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">']
    for k in range(5):
        v = ymin + (ymax - ymin) * k / 4
        s.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="{LINEA}" stroke-width="1"/>'
                 f'<text x="{L - 8}" y="{Y(v) + 4:.1f}" text-anchor="end" font-family="Alegreya Sans" font-size="13" '
                 f'fill="{GRIS}">{v:,.1f}</text>')
    if ymin < 0 < ymax:
        s.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(0):.1f}" y2="{Y(0):.1f}" stroke="{LANA}" stroke-width="1" '
                 f'stroke-dasharray="3 4"/>')
    for serie, color, ancho in ((peor, "#A9A197", 1.6), (prom, MILPA, 2.2), (mejor, VIOLETA, 3)):
        pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(serie))
        s.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{ancho}" '
                 f'stroke-linejoin="round" stroke-linecap="round"/>')
    x = X(gen_sel - 1)
    s.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{T}" y2="{H - B}" stroke="{GRANA}" stroke-width="1.5"/>'
             f'<circle cx="{x:.1f}" cy="{Y(mejor[gen_sel - 1]):.1f}" r="5" fill="{GRANA}"/>')
    for g in (1, n // 4, n // 2, 3 * n // 4, n):
        g = max(1, g)
        s.append(f'<text x="{X(g - 1):.1f}" y="{H - 12}" text-anchor="middle" font-family="Alegreya Sans" font-size="13" '
                 f'fill="{GRIS}">{g}</text>')
    s.append(f'<text x="{(L + W) / 2:.1f}" y="{H}" text-anchor="middle" font-family="Alegreya Sans" font-size="13" '
             f'font-weight="700" fill="{GRIS}">generación</text></svg>')
    return "".join(s)


def mini_graficas(historia, gen_sel):
    """Una gráfica pequeña por cada variable a optimizar, con el valor del mejor individuo por generación."""
    W, H = 220, 70
    piezas = []
    n = len(historia)
    for k, nombre in G.NOMBRES_VO.items():
        serie = [h["eval"]["vo"][k] for h in historia]
        lo, hi = min(serie), max(serie)
        rng = (hi - lo) or 1
        pts = " ".join(f"{4 + (W - 8) * i / max(1, n - 1):.1f},{H - 6 - (H - 12) * (v - lo) / rng:.1f}"
                       for i, v in enumerate(serie))
        x = 4 + (W - 8) * (gen_sel - 1) / max(1, n - 1)
        v = serie[gen_sel - 1]
        txt = f"${v:,.0f}" if k == "costo" else f"{v:,.1f}"
        meta = "max" if k in MAYOR_ES_MEJOR else "min"
        piezas.append(f'<div class="dt-mini"><div class="nom">{nombre}<span>{meta}</span></div>'
                      f'<div class="val">{txt}</div><svg viewBox="0 0 {W} {H}">'
                      f'<polyline points="{pts}" fill="none" stroke="{VIOLETA}" stroke-width="2"/>'
                      f'<line x1="{x:.1f}" x2="{x:.1f}" y1="2" y2="{H - 2}" stroke="{GRANA}" stroke-width="1.2"/>'
                      f'</svg></div>')
    return f'<div class="dt-minis">{"".join(piezas)}</div>'


def mapa(ev=None, com=None):
    """Los Altos de Chiapas: comunidades, carreteras y, si hay plan, de dónde viene cada mujer."""
    com = com or D.comunidades_base()
    pos = {k: v[5] for k, v in D.NUCLEOS.items()} | {D.BASE: D.POS_BASE}
    s = ['<svg viewBox="0 0 800 480" xmlns="http://www.w3.org/2000/svg">']
    for a, b, km in D.TRAMOS:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        s.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{LINEA}" stroke-width="3" stroke-linecap="round"/>'
                 f'<text x="{(x1 + x2) / 2 + 6:.0f}" y="{(y1 + y2) / 2 - 5:.0f}" font-family="Alegreya Sans" '
                 f'font-size="12" fill="#A39A8F">{km}</text>')

    sedes = {}
    if ev:
        for j in ev["plan"]:
            sedes.setdefault(j.sede, []).append(j)
            sx, sy = pos[j.sede]
            for n, llegan in j.detalle["por_nucleo"].items():
                if n == j.sede:
                    continue
                nx, ny = pos[n]
                cx, cy = (nx + sx) / 2 + (sy - ny) * 0.18, (ny + sy) / 2 + (nx - sx) * 0.18
                s.append(f'<path d="M{nx} {ny} Q{cx:.0f} {cy:.0f} {sx} {sy}" fill="none" stroke="{MILPA}" '
                         f'stroke-width="{1.2 + llegan / 14:.1f}" stroke-linecap="round" opacity=".55"/>')

    bx, by = D.POS_BASE
    s.append(f'<rect x="{bx - 11}" y="{by - 11}" width="22" height="22" rx="4" fill="{LANA}"/>'
             f'<path d="M{bx} {by - 6} V{by + 6} M{bx - 6} {by} H{bx + 6}" stroke="{MANTA}" stroke-width="2.6"/>'
             f'<text x="{bx}" y="{by + 30}" text-anchor="middle" font-family="Alegreya Sans" font-weight="700" '
             f'font-size="14" fill="{LANA}">{D.NOMBRE_BASE}</text>'
             f'<text x="{bx}" y="{by + 45}" text-anchor="middle" font-family="Alegreya Sans" font-size="12" '
             f'fill="{GRIS}">base y laboratorio</text>')

    for n, (nombre, _, _, _, _, (x, y)) in D.NUCLEOS.items():
        mujeres, riesgo = com[n]["mujeres"], com[n]["riesgo"]
        r = 7 + math.sqrt(max(0, mujeres)) / 9
        es_sede = n in sedes
        s.append(f'<circle cx="{x}" cy="{y}" r="{r:.1f}" fill="{VIOLETA if es_sede else HOJA}" '
                 f'stroke="{VIOLETA if es_sede else LANA}" stroke-width="1.6" opacity="{1 if es_sede else .95}"/>')
        if riesgo > D.RIESGO_ALTO:
            s.append(f'<circle cx="{x}" cy="{y}" r="{r + 4.5:.1f}" fill="none" stroke="{GRANA}" stroke-width="2.2"/>')
        s.append(f'<text x="{x}" y="{y + r + 17:.0f}" text-anchor="middle" font-family="Alegreya Sans" font-weight="700" '
                 f'font-size="14" fill="{LANA}" stroke="{HOJA}" stroke-width="4" paint-order="stroke">{nombre}</text>')
        if es_sede:
            dias = ", ".join(str(j.dia) for j in sorted(sedes[n], key=lambda j: j.dia))
            texto = f"día {dias}" if len(sedes[n]) == 1 else f"días {dias}"
            ancho = 16 + 6.6 * len(texto)
            s.append(f'<rect x="{x - ancho / 2:.0f}" y="{y - r - 27:.0f}" width="{ancho:.0f}" height="20" rx="10" '
                     f'fill="{LANA}"/><text x="{x}" y="{y - r - 13:.0f}" text-anchor="middle" font-family="Alegreya Sans" '
                     f'font-weight="800" font-size="13" fill="{MANTA}">{texto}</text>')
    s.append("</svg>")
    return "".join(s)


def hora(h):
    return f"{int(h)}:{'30' if h % 1 else '00'}"


# ---------------------------------------------------------------------
# La página
# ---------------------------------------------------------------------

class Vista:
    PASOS = (("escenario", "Elige el escenario"), ("evolucionar", "Evoluciona"), ("evolucion", "Mira la evolución"),
             ("plan", "Revisa el plan"), ("comparar", "Compara"))

    def __init__(self):
        self.ent = copy.deepcopy(D.ESCENARIOS[0])
        self.par = G.Parametros()
        self.res = None
        self.gen_sel, self.vista, self.pestana = 1, "1", "cal"
        self.vistos = set()
        self.aviso_cambios = False
        self.timer = ui.timer(0.05, self._avanzar, active=False)
        self._construir()
        self.cargar()

    # ---------------- construcción ----------------
    def _construir(self):
        with ui.element("div").classes("dt-cabeza"):
            with ui.element("div"):
                ui.html('<div class="dt-marca">Detecta <em>a Tiempo</em></div>', sanitize=False)
                ui.label("Jornadas móviles de Papanicolaou en los Altos de Chiapas, planeadas con un algoritmo genético"
                         ).classes("dt-lema")
            ui.html('<div class="dt-sello">Fundamentos de IA, 7° C<br>11 comunidades tsotsiles y tseltales<br>'
                    'Selección, cruza, mutación y poda</div>', sanitize=False)
        ui.html(franja_textil(), sanitize=False).classes("w-full")
        with ui.element("div").classes("dt-cuerpo"):
            self._entradas()
            self._centro()
            self._cuaderno()

    def _titulo(self, texto, pista):
        ui.label(texto).classes("dt-titulo")
        ui.label(ap.PISTA[pista]).classes("dt-pista")

    def _entradas(self):
        with ui.element("div").classes("dt-hoja"):
            with ui.element("div").classes("dt-bloque"):
                self._titulo("Escenario", "escenario")
                with ui.row().classes("w-full no-wrap items-center gap-2"):
                    self.sel = ui.select({i: e.nombre for i, e in enumerate(D.ESCENARIOS)}, value=0) \
                        .props("outlined dense options-dense").classes("grow")
                    ui.html('<span class="dt-op">Cargar</span>', sanitize=False).on("click", self.cargar)

            with ui.element("div").classes("dt-bloque"):
                self._titulo("Recursos del mes", "recursos")
                self.campos = {}
                with ui.element("div").classes("dt-dos"):
                    for clave, etiqueta, mn, mx in (("jornadas", "Jornadas", 3, 10), ("presupuesto", "Presupuesto", 5000, 500000),
                                                    ("personal", "Toman muestra", 1, 8), ("registro", "Registro", 1, 4),
                                                    ("traductores", "Traductores", 0, 4), ("pruebas", "Pruebas", 50, 3000)):
                        self.campos[clave] = ui.number(etiqueta, min=mn, max=mx, format="%.0f").props("outlined dense")

            with ui.element("div").classes("dt-bloque"):
                self._titulo("Días de la unidad móvil", "dias")
                self.dias_el = {}
                with ui.element("div").classes("dt-dias"):
                    for d in "LMMJVSD":
                        ui.label(d).classes("dt-semana")
                    for dia in range(1, 31):
                        el = ui.html(f"<span>{dia}</span>", sanitize=False).classes("dt-dia")
                        el.on("click", lambda d=dia: self.alternar_dia(d))
                        self.dias_el[dia] = el

            with ui.element("div").classes("dt-bloque"):
                self._titulo("Algoritmo genético", "algoritmo")
                self.ag = {}
                with ui.element("div").classes("dt-dos"):
                    for clave, etiqueta, fmt in (("poblacion", "Población", "%.0f"), ("generaciones", "Generaciones", "%.0f"),
                                                 ("prob_cruza", "Prob. de cruza", "%.2f"),
                                                 ("prob_mutacion", "Prob. de mutación", "%.2f"), ("semilla", "Semilla", "%.0f")):
                        self.ag[clave] = ui.number(etiqueta, format=fmt, value=getattr(self.par, clave)) \
                            .props("outlined dense")
                ui.label("Estrategia de cada etapa").classes("dt-sub")
                self.estr = {}
                for clave, etiqueta in (("parejas", "Generación de parejas"), ("cruza", "Cruza"),
                                        ("mutacion", "Mutación"), ("poda", "Poda")):
                    self.estr[clave] = ui.select(G.ESTRATEGIAS[clave], value=getattr(self.par, clave),
                                                 label=etiqueta).props("outlined dense options-dense").classes("w-full")

            self.boton = ui.button("Evolucionar", on_click=self.evolucionar).classes("dt-boton w-full")

    def _centro(self):
        with ui.element("div").classes("dt-centro"):
            with ui.element("div").classes("dt-pasos"):
                self.pasitos = {}
                for i, (clave, texto) in enumerate(self.PASOS, 1):
                    if i > 1:
                        ui.html("<span>›</span>", sanitize=False).classes("sep")
                    el = ui.html(f'<span class="bola">{i}</span><span>{texto}</span>', sanitize=False).classes("dt-paso")
                    el.on("click", lambda c=clave: self.ir_al_paso(c))
                    self.pasitos[clave] = el

            with ui.element("div").classes("dt-panel"):
                with ui.element("div").classes("dt-panel-tit"):
                    ui.html("<b>Evolución de la aptitud</b>", sanitize=False)
                    ui.html(f'<span class="dt-leyenda"><b style="color:{VIOLETA}">mejor</b>, '
                            f'<b style="color:{MILPA}">promedio</b> y <b style="color:#A9A197">peor</b> de cada '
                            f'generación, medidos después de la mutación y antes de la poda</span>', sanitize=False)
                self.graf = ui.html("", sanitize=False)
                with ui.element("div").classes("dt-control"):
                    self.play = ui.html("<span>▶</span>", sanitize=False).classes("dt-play")
                    self.play.on("click", self.reproducir)
                    self.slider = ui.slider(min=1, max=2, value=1, on_change=lambda e: self.ver_gen(int(e.value))) \
                        .props("color=primary").classes("grow")
                    self.lbl_gen = ui.label("").classes("dt-gen")

            with ui.element("div").classes("dt-panel"):
                with ui.element("div").classes("dt-panel-tit"):
                    ui.html("<b>Evolución de las variables a optimizar</b>", sanitize=False)
                    ui.html('<span class="dt-leyenda">valor del mejor individuo en cada generación</span>',
                            sanitize=False)
                self.vos = ui.html('<div class="dt-leyenda" style="padding:14px 0">Aparece al evolucionar.</div>',
                                   sanitize=False)

            with ui.element("div").classes("dt-panel"):
                with ui.element("div").classes("dt-panel-tit"):
                    ui.html("<b>Mapa del plan</b>", sanitize=False)
                    with ui.element("div").classes("dt-opciones"):
                        self.ops = {}
                        for clave, texto in (("gen", "Generación elegida"), ("1", "Plan 1"), ("2", "Plan 2"),
                                             ("3", "Plan 3"), ("ojo", "Plan a ojo")):
                            el = ui.html(f"<span>{texto}</span>", sanitize=False).classes("dt-op" + (" ojo" if clave == "ojo" else ""))
                            el.on("click", lambda c=clave: self.elegir_vista(c))
                            self.ops[clave] = el
                self.map = ui.html(mapa(), sanitize=False)
                ui.label("Círculo: comunidad, más grande si viven más mujeres de 25 a 64 años. Anillo rojo: riesgo alto. "
                         "Morado: sede de una jornada. Líneas verdes: mujeres que viajan a la sede, más gruesa si son más."
                         ).classes("dt-leyenda")

            with ui.element("div").classes("dt-cifras"):
                self.cifras = {}
                for clave, texto in (("atendidas", "mujeres atendidas"), ("sospechosos", "casos sospechosos"),
                                     ("costo", "costo del mes"), ("aptitud", "aptitud, producto")):
                    with ui.element("div").classes("dt-cifra"):
                        self.cifras[clave] = ui.html("<div class='n'>—</div>", sanitize=False)
                        ui.label(texto).classes("t")

            with ui.element("div").classes("dt-pestanas"):
                self.tabs = {}
                for clave, texto in (("cal", "Calendario"), ("jor", "Jornadas"), ("var", "Las 10 variables"),
                                     ("reg", "Reglas"), ("gen", "Mejor por generación"), ("com", "Comunidades")):
                    el = ui.label(texto).classes("dt-pestana" + (" activo" if clave == "cal" else ""))
                    el.on("click", lambda c=clave: self.cambiar_pestana(c))
                    self.tabs[clave] = el
            self.panel = ui.element("div").classes("dt-contenido")

    def _cuaderno(self):
        with ui.element("div").classes("dt-cuaderno"):
            ui.label("Cuaderno de la jornada").classes("eti")
            self.c_tit = ui.html("", sanitize=False)
            with ui.element("div"):
                ui.label("Qué está pasando").classes("eti")
                self.c_ves = ui.html("", sanitize=False)
            with ui.element("div"):
                ui.label("Por qué").classes("eti")
                self.c_porque = ui.html("", sanitize=False)
            with ui.element("div"):
                ui.label("Dilo así").classes("eti").style("margin-bottom:6px")
                self.c_dilo = ui.html("", sanitize=False).classes("dt-dilo")
            self.c_preg = ui.html("", sanitize=False)
            self.c_cromo = ui.html("", sanitize=False)
            ui.label("Las palabras con punteado explican su significado al pasar el cursor.").classes("dt-tip")

    # ---------------- cuaderno ----------------
    def escribir(self, nota):
        self.c_tit.content = f"<h2>{nota['titulo']}</h2>"
        self.c_ves.content = f"<p>{nota['ves']}</p>"
        self.c_porque.content = f"<p>{nota['porque']}</p>"
        self.c_dilo.content = nota["dilo"]
        q, a = nota["pregunta"]
        self.c_preg.content = f'<details class="dt-preg"><summary>{q}</summary><p>{a}</p></details>'

    def cromosoma(self, ev):
        if not ev:
            self.c_cromo.content = ""
            return
        cab = '<div class="cab"></div>' + "".join(f'<div class="cab">{t}</div>' for _, t in ap.GLOSA_GENES)
        filas = ""
        for k, j in enumerate(ev["plan"], 1):
            val = [CORTO[j.sede], j.dia, hora(j.hora), f"{j.duracion:g}", j.personal, j.registro,
                   j.traductores, j.pruebas, j.aviso]
            filas += f'<div class="n">J{k}</div>' + "".join(f'<div class="g">{v}</div>' for v in val)
        self.c_cromo.content = (f'<div><span class="eti">Así se ve el {ap.t("individuo", "individuo")}</span>'
                                f'<p style="font-size:14px">Cada fila es una jornada y cada casilla es un '
                                f'{ap.t("gen", "gen")}.</p><div class="dt-cromo">{cab}{filas}</div></div>')

    # ---------------- ruta de uso ----------------
    def marcar(self, clave):
        self.vistos.add(clave)
        actual = next((c for c, _ in self.PASOS if c not in self.vistos), None)
        for c, el in self.pasitos.items():
            el.classes(remove="hecho actual")
            if c in self.vistos:
                el.classes(add="hecho")
            elif c == actual:
                el.classes(add="actual")

    async def ir_al_paso(self, clave):
        if clave == "escenario":
            self.cargar()
        elif clave == "evolucionar":
            await self.evolucionar()
        elif self.res is None:
            ui.notify("Primero presiona Evolucionar.", position="top")
        elif clave == "evolucion":
            self.ver_gen(1)
            self.reproducir()
        elif clave == "plan":
            self.elegir_vista("1")
        else:
            self.elegir_vista("ojo")
            self.cambiar_pestana("var")

    # ---------------- entradas ----------------
    def cargar(self):
        self.ent = copy.deepcopy(D.ESCENARIOS[self.sel.value or 0])
        for clave, campo in self.campos.items():
            campo.value = getattr(self.ent, clave)
        self.pintar_dias()
        self.res = None
        self.timer.active = False
        self.graf.content = ('<div class="dt-leyenda" style="padding:30px 0;text-align:center">'
                             'Presiona Evolucionar para ver cómo mejoran los planes generación tras generación.</div>')
        self.vos.content = '<div class="dt-leyenda" style="padding:14px 0">Aparece al evolucionar.</div>'
        self.lbl_gen.text = ""
        self.map.content = mapa(None, self.ent.comunidades)
        for c in self.cifras.values():
            c.content = "<div class='n'>—</div>"
        self.escribir(ap.bienvenida(self.ent))
        self.cromosoma(None)
        self.vistos = set()
        self.marcar("escenario")
        self.pintar_panel()

    def alternar_dia(self, d):
        if d in self.ent.dias:
            self.ent.dias.remove(d)
        else:
            self.ent.dias = sorted(self.ent.dias + [d])
        self.pintar_dias()

    def pintar_dias(self):
        for d, el in self.dias_el.items():
            el.classes(add="si") if d in self.ent.dias else el.classes(remove="si")

    def leer(self):
        for clave, campo in self.campos.items():
            if campo.value is None:
                raise ValueError("Falta llenar un recurso del mes.")
            setattr(self.ent, clave, int(campo.value))
        if len(self.ent.dias) < self.ent.jornadas:
            raise ValueError(f"Hay {self.ent.jornadas} jornadas y solo {len(self.ent.dias)} días disponibles.")
        par = G.Parametros()
        for clave, campo in self.ag.items():
            if campo.value is None:
                raise ValueError("Falta llenar un parámetro del algoritmo.")
            setattr(par, clave, type(getattr(par, clave))(campo.value))
        for clave, campo in self.estr.items():
            setattr(par, clave, campo.value)
        if par.poblacion < 4 or par.generaciones < 2:
            raise ValueError("La población debe ser de al menos 4 y las generaciones de al menos 2.")
        self.par = par

    # ---------------- algoritmo ----------------
    async def evolucionar(self):
        try:
            self.leer()
        except ValueError as e:
            ui.notify(str(e), color="negative", position="top")
            return
        self.timer.active = False
        self.boton.disable()
        self.boton.text = "Evolucionando..."
        self.res = await run.io_bound(G.evolucionar, copy.deepcopy(self.ent), self.par)
        self.aviso_cambios = False
        self.boton.enable()
        self.boton.text = "Evolucionar"
        n = len(self.res["historia"])
        self.slider._props["max"] = n
        self.slider.update()
        self.gen_sel = n
        self.slider.value = n
        self.marcar("evolucionar")
        self.escribir(ap.evolucion(self.res["historia"], self.par))
        self.vista = "1"
        self.dibujar()

    def ver_gen(self, k):
        if not self.res:
            return
        self.gen_sel = max(1, min(int(k), len(self.res["historia"])))
        if int(self.slider.value or 1) != self.gen_sel:
            self.slider.value = self.gen_sel
        self.vista = "gen"
        if self.gen_sel != len(self.res["historia"]):
            self.marcar("evolucion")
        self.escribir(ap.generacion(self.res["historia"][self.gen_sel - 1], len(self.res["historia"])))
        self.dibujar()

    def reproducir(self):
        if not self.res:
            return
        if self.timer.active:
            self.timer.active = False
            return
        if self.gen_sel >= len(self.res["historia"]):
            self.ver_gen(1)
        self.timer.active = True

    def _avanzar(self):
        if self.res and self.gen_sel < len(self.res["historia"]):
            self.ver_gen(self.gen_sel + 1)
        else:
            self.timer.active = False

    # ---------------- vistas ----------------
    def evaluacion(self):
        if not self.res:
            return None
        if self.vista == "gen":
            return self.res["historia"][self.gen_sel - 1]["eval"]
        if self.vista == "ojo":
            return self.res["a_ojo"]
        k = int(self.vista) - 1
        return self.res["mejores"][min(k, len(self.res["mejores"]) - 1)][1]

    def elegir_vista(self, clave):
        if not self.res:
            ui.notify("Primero presiona Evolucionar.", position="top")
            return
        self.timer.active = False
        self.vista = clave
        ev = self.evaluacion()
        if clave == "ojo":
            self.marcar("comparar")
            self.escribir(ap.comparacion(self.res["mejores"][0][1], self.res["a_ojo"]))
        elif clave != "gen":
            self.marcar("plan")
            self.escribir(ap.plan(ev, f"Plan {clave}, de los tres mejores"))
        self.dibujar()

    def dibujar(self):
        ev = self.evaluacion()
        if self.res:
            self.graf.content = grafica(self.res["historia"], self.gen_sel)
            self.vos.content = mini_graficas(self.res["historia"], self.gen_sel)
            self.lbl_gen.text = f"Generación {self.gen_sel} de {len(self.res['historia'])}"
        for c, el in self.ops.items():
            el.classes(add="activo") if c == self.vista else el.classes(remove="activo")
        self.map.content = mapa(ev, self.ent.comunidades)
        if ev:
            vo = ev["vo"]
            self.cifras["atendidas"].content = f"<div class='n'>{vo['atendidas']:,.0f}</div>"
            self.cifras["sospechosos"].content = f"<div class='n'>{vo['sospechosos']:,.0f}</div>"
            self.cifras["costo"].content = f"<div class='n'>${vo['costo'] / 1000:,.1f} mil</div>"
            self.cifras["aptitud"].content = f"<div class='n'>{ev['aptitud']:,.2f}</div>"
        self.cromosoma(ev)
        self.pintar_panel()

    def cambiar_pestana(self, clave):
        self.pestana = clave
        for c, el in self.tabs.items():
            el.classes(add="activo") if c == clave else el.classes(remove="activo")
        if clave == "var" and self.res:
            self.marcar("comparar")
        if clave == "com":
            self.timer.active = False
            self.escribir(ap.comunidades())
        self.pintar_panel()

    def pintar_panel(self):
        self.panel.clear()
        ev = self.evaluacion()
        with self.panel:
            if self.pestana == "com":
                self._comunidades()
                return
            if not ev:
                ui.label("Aquí aparecerán el calendario, las jornadas, las 10 variables y las reglas del plan.") \
                    .classes("dt-pista mt-3")
                return
            if self.pestana == "cal":
                self._calendario(ev)
            elif self.pestana == "jor":
                self._jornadas(ev)
            elif self.pestana == "var":
                self._variables(ev)
            elif self.pestana == "gen":
                self._por_generacion()
            else:
                if ev["reglas"]:
                    for r in ev["reglas"]:
                        ui.label(f"✕ {r}").classes("dt-regla")
                else:
                    ui.label("✓ Este plan cumple todas las reglas: presupuesto, pruebas, horario, un solo lugar por día "
                             "y una jornada en cada municipio de riesgo alto.").classes("dt-ok mt-3")

    def _comunidades(self):
        ui.label("Estas son las entradas de cada comunidad para este mes. Salen de la base de conocimiento de datos.py, "
                 "que nunca se modifica: aquí cambias una copia. Cambia un valor, presiona Evolucionar y el algoritmo "
                 "planea con los datos nuevos.").classes("dt-pista mt-3")
        with ui.element("div").classes("dt-com mt-2"):
            for t in ("Comunidad", "Lengua", "Mujeres de 25 a 64", "% lengua indígena", "Factor de riesgo", ""):
                ui.label(t).classes("cab")
            for n, d in D.NUCLEOS.items():
                c = self.ent.comunidades[n]
                ui.label(d[0]).classes("nom")
                ui.label(d[3]).classes("len")
                ui.number(value=c["mujeres"], min=0, max=200000, step=500, format="%.0f",
                          on_change=lambda e, n=n: self.cambiar_comunidad(n, "mujeres", e.value)).props("outlined dense")
                ui.number(value=c["lengua"], min=0, max=100, step=5, format="%.0f",
                          on_change=lambda e, n=n: self.cambiar_comunidad(n, "lengua", e.value)).props("outlined dense")
                ui.number(value=c["riesgo"], min=0, max=5, step=0.1, format="%.1f",
                          on_change=lambda e, n=n: self.cambiar_comunidad(n, "riesgo", e.value)).props("outlined dense")
                alto = c["riesgo"] > D.RIESGO_ALTO
                ui.label("riesgo alto" if alto else "").classes("alto")
        with ui.row().classes("items-center gap-3 mt-3"):
            ui.html('<span class="dt-op">Restablecer valores originales</span>', sanitize=False) \
                .on("click", self.restablecer_comunidades)
            ui.label("Prueba: sube el riesgo de Oxchuc a 2.5 y evoluciona. Ahora el plan tiene que ir a Oxchuc.") \
                .classes("dt-pista")

    def cambiar_comunidad(self, n, campo, valor):
        if valor is None:
            return
        antes = self.ent.comunidades[n]["riesgo"] > D.RIESGO_ALTO
        self.ent.comunidades[n][campo] = float(valor) if campo == "riesgo" else int(valor)
        despues = self.ent.comunidades[n]["riesgo"] > D.RIESGO_ALTO
        self.map.content = mapa(self.evaluacion(), self.ent.comunidades)
        if antes != despues:
            self.pintar_panel()
        if self.res and not self.aviso_cambios:
            self.aviso_cambios = True
            ui.notify("Cambiaste las entradas de una comunidad. Presiona Evolucionar para planear con los datos nuevos.",
                      position="top")

    def restablecer_comunidades(self):
        self.ent.comunidades = D.comunidades_base()
        self.map.content = mapa(self.evaluacion(), self.ent.comunidades)
        self.pintar_panel()

    def _calendario(self, ev):
        por_dia = {j.dia: j for j in ev["plan"]}
        with ui.element("div").classes("dt-cal mt-3"):
            for d in "LMMJVSD":
                ui.label(d).classes("cab")
            for dia in range(1, 31):
                j = por_dia.get(dia)
                clase = "dt-cel" + (" j" if j else "") + ("" if dia in self.ent.dias else " no")
                with ui.element("div").classes(clase) as cel:
                    ui.html(f'<div class="d">{dia}</div>', sanitize=False)
                    if j:
                        ui.html(f'<div class="s">{D.NUCLEOS[j.sede][0]}</div>'
                                f'<div>{hora(j.hora)} a {hora(j.hora + j.duracion)}</div>'
                                f'<div>{j.detalle["atendidas"]:.0f} mujeres</div>', sanitize=False)
                if j:
                    cel.on("click", lambda j=j: self.escribir(ap.jornada(j)))

    def _jornadas(self, ev):
        filas = ""
        for k, j in enumerate(ev["plan"]):
            d = j.detalle
            filas += (f'<tr class="clic" data-k="{k}"><td>{j.dia}</td><td>{D.NUCLEOS[j.sede][0]}</td>'
                      f'<td>{hora(j.hora)} a {hora(j.hora + j.duracion)}</td><td>{j.personal}, {j.registro}, '
                      f'{j.traductores}</td><td>{j.pruebas}</td><td>{j.aviso}</td><td>{d["llegan"]:.0f}</td>'
                      f'<td>{d["atendidas"]:.0f}</td><td>${d["costo"]:,.0f}</td></tr>')
        tabla = ui.html('<table class="dt-tabla mt-2"><tr><th>Día</th><th>Sede</th><th>Horario</th>'
                        '<th>Toma, registro, traductores</th><th>Pruebas</th><th>Aviso</th><th>Llegan</th>'
                        f'<th>Atendidas</th><th>Costo</th></tr>{filas}</table>', sanitize=False)
        vo = ev["vo"]
        resumen = "".join(f'<tr><td>{G.NOMBRES_VO[k]}</td><td>{("$" + format(vo[k], ",.0f")) if k == "costo" else format(vo[k], ",.1f")}</td>'
                          f'<td>{"maximizar" if k in G.MAXIMIZAR else "minimizar"}</td></tr>' for k in G.NOMBRES_VO)
        ui.html('<table class="dt-tabla mt-3"><tr><th>Resumen de las variables a optimizar</th><th>Valor</th>'
                f'<th>Objetivo</th></tr>{resumen}<tr><td><b>Aptitud</b></td><td><b>{ev["aptitud"]:,.3f}</b></td>'
                '<td>maximizar</td></tr></table>', sanitize=False)
        ui.label("Toca el calendario para que el cuaderno explique una jornada.").classes("dt-pista mt-1")

    def _por_generacion(self):
        """Tabla del mejor individuo de cada generación, como piden las salidas esperadas."""
        if not self.res:
            return
        filas = ""
        for h in self.res["historia"]:
            vo, sel = h["eval"]["vo"], h["gen"] == self.gen_sel
            sedes = ", ".join(sorted({D.NUCLEOS[j.sede][0].replace("San Juan ", "").replace("San Andrés ", "").replace(" del Valle", "") for j in h["eval"]["plan"]}))
            filas += (f'<tr class="{"sel" if sel else ""}"><td>{h["gen"]}</td>'
                      f'<td><b>{h["mejor"]:,.3f}</b></td><td>{vo["atendidas"]:.0f}</td><td>{vo["sospechosos"]:.1f}</td>'
                      f'<td>${vo["costo"]:,.0f}</td><td>{vo["sin_estudio"]:.0f}</td><td>{vo["nucleos"]:.0f}</td>'
                      f'<td>{len(h["eval"]["reglas"])}</td><td>{sedes}</td></tr>')
        ui.html('<div class="dt-scroll"><table class="dt-tabla mt-2"><tr><th>Gen</th><th>Aptitud</th><th>Atendidas</th>'
                '<th>Sospechosos</th><th>Costo</th><th>Sin estudio</th><th>Núcleos</th><th>Reglas rotas</th>'
                f'<th>Sedes</th></tr>{filas}</table></div>', sanitize=False)
        ui.label("Cada fila es el mejor individuo de esa generación. La fila marcada es la que tiene la barra.") \
            .classes("dt-pista mt-1")

    def _variables(self, ev):
        if self.vista == "ojo":
            ev = self.res["mejores"][0][1]
        ojo = self.res["a_ojo"]["vo"]
        filas = ""
        for k, nombre in G.NOMBRES_VO.items():
            a, b = ev["vo"][k], ojo[k]
            mejor_a = a > b if k in MAYOR_ES_MEJOR else a < b
            fmt = (lambda v: f"${v:,.0f}") if k == "costo" else (lambda v: f"{v:,.1f}")
            filas += (f'<tr><td>{nombre}</td><td class="{"mejor" if mejor_a else ""}">{fmt(a)}</td>'
                      f'<td class="{"mejor" if (not mejor_a and a != b) else ""}">{fmt(b)}</td>'
                      f'<td>{"maximizar" if k in MAYOR_ES_MEJOR else "minimizar"}</td></tr>')
        nombre = "Plan 1 del genético" if self.vista == "ojo" else "Plan que estás viendo"
        ui.html(f'<table class="dt-tabla mt-2"><tr><th>Variable a optimizar</th><th>{nombre}</th><th>Plan a ojo</th>'
                f'<th>Objetivo</th></tr>{filas}<tr><td><b>Aptitud</b></td><td><b>{ev["aptitud"]:,.3f}</b></td>'
                f'<td><b>{self.res["a_ojo"]["aptitud"]:,.3f}</b></td><td>maximizar</td></tr></table>', sanitize=False)
        ui.label("En verde, el que gana en cada variable.").classes("dt-pista mt-1")


@ui.page("/")
def inicio():
    ui.add_css(CARPETA / "estilo.css")
    ui.colors(primary=VIOLETA, secondary=MILPA, accent=MILPA, negative=GRANA, positive=MILPA)
    Vista()


if __name__ in {"__main__", "__mp_main__"}:
    ui.run(title="Detecta a Tiempo", favicon=CARPETA / "icono.svg", language="es", reload=False, port=8081, show=True)
