# =====================================================================
#   DETECTA A TIEMPO · VIDEO RESUMEN DEL PROCESO DE OPTIMIZACIÓN
#   Por cada escenario guarda docs/video/escN_evolucion.mp4:
#     izquierda -> la aptitud del mejor, promedio y peor que va creciendo
#     derecha   -> el mapa con las sedes del mejor individuo de esa generación
#     abajo     -> las variables a optimizar del mejor individuo
#
#   python video.py      (necesita matplotlib y ffmpeg)
# =====================================================================

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FFMpegWriter

import datos as D
import genetico as G

SALIDA = Path(__file__).parent / "docs" / "video"
VIOLETA, MILPA, GRIS, GRANA, LANA = "#5E3A6E", "#56723F", "#A9A197", "#A3243B", "#1E1B18"


def video(ent, ruta, cada=2):
    res = G.evolucionar(ent)
    hist = res["historia"]
    gens = [h["gen"] for h in hist]
    tope = max(h["mejor"] for h in hist) * 1.15

    fig = plt.figure(figsize=(12, 6.2), dpi=110)
    ax1 = fig.add_axes([0.06, 0.30, 0.42, 0.58])
    ax2 = fig.add_axes([0.53, 0.16, 0.44, 0.68])
    texto = fig.text(0.06, 0.05, "", fontsize=10.5, family="monospace", va="bottom")
    fig.suptitle(f"Detecta a Tiempo · {ent.nombre}", fontsize=14, fontweight="bold")

    escritor = FFMpegWriter(fps=12)
    with escritor.saving(fig, str(ruta), dpi=110):
        for k in list(range(0, len(hist), cada)) + [len(hist) - 1] * 18:
            h = hist[k]
            ax1.clear()
            ax1.plot(gens[:k + 1], [x["peor"] for x in hist[:k + 1]], color=GRIS, lw=1, label="Peor")
            ax1.plot(gens[:k + 1], [x["promedio"] for x in hist[:k + 1]], color=MILPA, lw=1.6, label="Promedio")
            ax1.plot(gens[:k + 1], [x["mejor"] for x in hist[:k + 1]], color=VIOLETA, lw=2.4, label="Mejor")
            ax1.set_xlim(1, len(hist)); ax1.set_ylim(0, tope)
            ax1.set_xlabel("Generación"); ax1.set_ylabel("Aptitud")
            ax1.set_title(f"Generación {h['gen']} · aptitud {h['mejor']:.3f}", fontsize=11)
            ax1.legend(frameon=False, loc="upper left"); ax1.grid(alpha=.25)

            ax2.clear(); ax2.set_axis_off(); ax2.set_xlim(220, 720); ax2.set_ylim(470, 40)
            pos = {n: d[5] for n, d in D.NUCLEOS.items()}; pos[D.BASE] = D.POS_BASE
            for a, b, _ in D.TRAMOS:
                ax2.plot([pos[a][0], pos[b][0]], [pos[a][1], pos[b][1]], color="#DDD5C8", lw=2, zorder=1)
            ev = h["eval"]
            sedes = {}
            for j in ev["plan"]:
                sedes.setdefault(j.sede, []).append(j.dia)
            for n, d in D.NUCLEOS.items():
                x, y = d[5]
                alto = ent.comunidades[n]["riesgo"] > D.RIESGO_ALTO
                ax2.scatter(x, y, s=60 + ent.comunidades[n]["mujeres"] / 45, zorder=3,
                            color=VIOLETA if n in sedes else "white", edgecolor=GRANA if alto else LANA, lw=2)
                ax2.text(x, y + 26, d[0], ha="center", fontsize=8)
                if n in sedes:
                    ax2.text(x, y - 24, "días " + ", ".join(map(str, sorted(sedes[n]))), ha="center", fontsize=7.5,
                             color="white", bbox=dict(boxstyle="round", fc=LANA, ec="none"))
            ax2.scatter(*D.POS_BASE, marker="s", s=120, color=LANA, zorder=3)
            ax2.text(D.POS_BASE[0], D.POS_BASE[1] + 26, "San Cristóbal, base", ha="center", fontsize=8)
            ax2.set_title("Sedes del mejor individuo (anillo rojo: riesgo alto)", fontsize=11)

            vo = ev["vo"]
            texto.set_text(
                f"Atendidas {vo['atendidas']:6.0f}   Sospechosos {vo['sospechosos']:5.1f}   Núcleos {vo['nucleos']:3.0f}   "
                f"Costo ${vo['costo']:9,.0f}   Sin estudio {vo['sin_estudio']:6.0f}\n"
                f"Horas sin pacientes {vo['horas_sin']:5.1f}   Sobrantes {vo['sobrantes']:5.0f}   "
                f"Sin lengua {vo['sin_lengua']:5.0f}   Distancia {vo['distancia']:4.1f} km   "
                f"Días resultado {vo['dias_resultado']:5.2f}   Reglas rotas {len(ev['reglas'])}")
            escritor.grab_frame()
    plt.close(fig)


if __name__ == "__main__":
    SALIDA.mkdir(parents=True, exist_ok=True)
    for i, ent in enumerate(D.ESCENARIOS, 1):
        video(ent, SALIDA / f"esc{i}_evolucion.mp4")
        print("listo", ent.nombre)
