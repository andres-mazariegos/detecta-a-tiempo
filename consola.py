# =====================================================================
#   DETECTA A TIEMPO · MODO CONSOLA
#   Corre el algoritmo genético sin interfaz y muestra el resultado.
#
#   python consola.py            -> escenario 1
#   python consola.py 2          -> escenario 2
#   python consola.py --todos    -> los tres escenarios
# =====================================================================

import sys

import datos as D
import genetico as G


def hora(h):
    return f"{int(h)}:{'30' if h % 1 else '00'}"


def mostrar(ent, par=G.Parametros()):
    print("=" * 78)
    print(f"{ent.nombre}: {ent.descripcion}")
    print(f"Jornadas {ent.jornadas}, presupuesto ${ent.presupuesto:,.0f}, toman muestra {ent.personal}, "
          f"registro {ent.registro}, traductores {ent.traductores}, pruebas {ent.pruebas}")
    print(f"Población {par.poblacion}, generaciones {par.generaciones}, cruza {par.prob_cruza}, "
          f"mutación {par.prob_mutacion}, semilla {par.semilla}")
    res = G.evolucionar(ent, par)

    print("\nEvolución de la aptitud, medida después de la mutación y antes de la poda")
    print(f"{'Gen':>5} {'Mejor':>12} {'Promedio':>12} {'Peor':>12}")
    for h in res["historia"]:
        if h["gen"] == 1 or h["gen"] % 15 == 0:
            print(f"{h['gen']:>5} {h['mejor']:>12,.0f} {h['promedio']:>12,.0f} {h['peor']:>12,.0f}")

    for k, (_, ev) in enumerate(res["mejores"], 1):
        print(f"\nPlan {k} · aptitud {ev['aptitud']:,.0f}")
        print(f"  {'Día':>3}  {'Sede':<22}{'Horario':<15}{'Toma':>5}{'Reg':>5}{'Trad':>5}{'Pruebas':>8}"
              f"{'Aviso':>6}{'Llegan':>8}{'Atend':>7}")
        for j in ev["plan"]:
            d = j.detalle
            print(f"  {j.dia:>3}  {D.NUCLEOS[j.sede][0]:<22}{hora(j.hora) + ' a ' + hora(j.hora + j.duracion):<15}"
                  f"{j.personal:>5}{j.registro:>5}{j.traductores:>5}{j.pruebas:>8}{j.aviso:>6}"
                  f"{d['llegan']:>8.0f}{d['atendidas']:>7.0f}")
        print("  Reglas rotas: " + ("ninguna" if not ev["reglas"] else "; ".join(ev["reglas"])))

    m, o = res["mejores"][0][1], res["a_ojo"]
    print(f"\n{'Variable a optimizar':<32}{'Plan 1':>14}{'Plan a ojo':>14}")
    for k, nombre in G.NOMBRES_VO.items():
        print(f"{nombre:<32}{m['vo'][k]:>14,.1f}{o['vo'][k]:>14,.1f}")
    print(f"{'Aptitud':<32}{m['aptitud']:>14,.0f}{o['aptitud']:>14,.0f}")
    print("Reglas rotas del plan a ojo: " + ("ninguna" if not o["reglas"] else "; ".join(o["reglas"])))


if __name__ == "__main__":
    if "--todos" in sys.argv:
        for e in D.ESCENARIOS:
            mostrar(e)
    else:
        n = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1
        mostrar(D.ESCENARIOS[max(1, min(n, len(D.ESCENARIOS))) - 1])
