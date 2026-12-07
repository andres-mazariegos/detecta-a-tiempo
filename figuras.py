# =====================================================================
#   DETECTA A TIEMPO · FIGURAS DEL REPORTE
#   Corre los tres escenarios y guarda en docs/figuras:
#     escN_aptitud.png    -> mejor, promedio y peor por generación
#     escN_variables.png  -> una gráfica por variable a optimizar,
#                            valor del mejor individuo por generación
#     escN_mejor_por_generacion.csv -> tabla del mejor individuo de cada
#                            generación: aptitud, 10 variables y cromosoma
#
#   python figuras.py      (necesita matplotlib)
# =====================================================================

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import datos as D
import genetico as G

SALIDA = Path(__file__).parent / "docs" / "figuras"
VIOLETA, MILPA, GRIS, GRANA = "#5E3A6E", "#56723F", "#A9A197", "#A3243B"
MAX = {"atendidas", "sospechosos", "nucleos"}


def aptitud(hist, ruta, titulo):
    g = [h["gen"] for h in hist]
    fig, ax = plt.subplots(figsize=(8, 3.6), dpi=170)
    ax.plot(g, [h["peor"] for h in hist], color=GRIS, lw=1.2, label="Peor")
    ax.plot(g, [h["promedio"] for h in hist], color=MILPA, lw=1.8, label="Promedio")
    ax.plot(g, [h["mejor"] for h in hist], color=VIOLETA, lw=2.4, label="Mejor")
    ax.set_ylim(0, max(h["mejor"] for h in hist) * 1.15)
    ax.set_xlabel("Generación")
    ax.set_ylabel("Aptitud")
    ax.set_title(titulo, fontsize=11)
    ax.legend(frameon=False, ncol=3, loc="upper left")
    ax.grid(alpha=.25)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    fig.tight_layout()
    fig.savefig(ruta)
    plt.close(fig)


def variables(hist, ruta, titulo):
    g = [h["gen"] for h in hist]
    fig, ejes = plt.subplots(2, 5, figsize=(13, 5.2), dpi=160)
    for ax, (k, nombre) in zip(ejes.flat, G.NOMBRES_VO.items()):
        serie = [h["eval"]["vo"][k] for h in hist]
        ax.plot(g, serie, color=VIOLETA if k in MAX else GRANA, lw=1.6)
        ax.set_title(f"{nombre}\n{'maximizar' if k in MAX else 'minimizar'}", fontsize=9.5)
        ax.tick_params(labelsize=8)
        ax.grid(alpha=.25)
        for lado in ("top", "right"):
            ax.spines[lado].set_visible(False)
    fig.suptitle(titulo, fontsize=12)
    fig.supxlabel("Generación", fontsize=10)
    fig.tight_layout()
    fig.savefig(ruta)
    plt.close(fig)


def tabla_por_generacion(hist, ruta):
    """Tabla del mejor individuo por generación, como piden las salidas esperadas."""
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["generacion", "aptitud_mejor", "aptitud_promedio", "aptitud_peor"] + list(G.NOMBRES_VO)
                   + ["reglas_rotas", "cromosoma"])
        for h in hist:
            vo = h["eval"]["vo"]
            w.writerow([h["gen"], f"{h['mejor']:.5f}", f"{h['promedio']:.5f}", f"{h['peor']:.5f}"]
                       + [f"{vo[k]:.2f}" for k in G.NOMBRES_VO] + [len(h["eval"]["reglas"]), h["individuo"]])


if __name__ == "__main__":
    SALIDA.mkdir(parents=True, exist_ok=True)
    for i, ent in enumerate(D.ESCENARIOS, 1):
        res = G.evolucionar(ent)
        aptitud(res["historia"], SALIDA / f"esc{i}_aptitud.png", f"Evolución de la aptitud, {ent.nombre}")
        variables(res["historia"], SALIDA / f"esc{i}_variables.png",
                  f"Evolución de las variables a optimizar del mejor individuo, {ent.nombre}")
        tabla_por_generacion(res["historia"], SALIDA / f"esc{i}_mejor_por_generacion.csv")
        print("listo", ent.nombre)
