<h1 align="center">Detecta a Tiempo</h1>

<p align="center">Un <b>algoritmo genético</b> que planea las jornadas móviles de Papanicolaou en 11 comunidades de los Altos de Chiapas,<br>
para atender a más mujeres en riesgo de cáncer cervicouterino con el mismo dinero y personal.</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.10%2B-5E3A6E">
  <img src="https://img.shields.io/badge/interfaz-NiceGUI-56723F">
  <img src="https://img.shields.io/badge/algoritmo-gen%C3%A9tico-A3243B">
</p>

![Interfaz](docs/img/interfaz.png)

## El problema

Chiapas es el estado con mayor mortalidad por cáncer cervicouterino del país, y este cáncer se puede detectar a tiempo
con el Papanicolaou. La Secretaría de Salud y el DIF organizan jornadas con unidades móviles, pero se planean a ojo:
en unas sedes llegan más mujeres de las que se atienden, en otras el personal espera, las muestras llegan tarde al
laboratorio y hay comunidades de riesgo alto que nunca reciben una jornada.

## Lo que decide el algoritmo

Cada **individuo** es un plan completo del mes. Cada jornada tiene 9 **genes**:

| Gen | Qué decide |
|---|---|
| Sede | En qué comunidad se hace la jornada |
| Día | Qué día del mes, solo días disponibles de la unidad móvil |
| Hora de inicio | De 7:00 a 15:00, cada media hora |
| Duración | De 2 a 8 horas |
| Toma de muestra | Cuántas personas toman el Papanicolaou |
| Registro | Cuántas personas registran a las mujeres |
| Traductores | Cuántos traductores de tsotsil o tseltal van |
| Pruebas | Cuántas pruebas se llevan |
| Aviso | Con cuántos días de anticipación se avisa |

## Lo que se optimiza

Mujeres atendidas, mujeres sin estudio, casos sospechosos, costo, horas sin pacientes, pruebas sobrantes, mujeres sin
explicación en su lengua, comunidades cubiertas, distancia promedio y días para el resultado. La **aptitud es el producto**
de las 10 variables, como pide la diapositiva 9: las que se maximizan multiplican y las que se minimizan pasan como
inversos `1 / (1 + O)`. Antes de multiplicar, cada variable se divide entre una escala de su orden de magnitud. Las reglas
rotas también pasan como inverso `1 / (1 + 10 · castigo)`: presupuesto, pruebas del almacén, horario, un solo lugar por día
y al menos una jornada en cada municipio de riesgo alto.

## Cómo evoluciona

Cada etapa tiene dos estrategias que se eligen desde la interfaz:

| Etapa | Principal | Alternativa |
|---|---|---|
| Parejas | Torneo de 3 | Aleatoria |
| Cruza | Uniforme por jornada | Un punto |
| Mutación | Pasos pequeños | Reinicio del gen |
| Poda | Los mejores sin repetir | Elitista con diversidad |

Se mide mejor, promedio y peor **después de la mutación y antes de la poda**. El resultado se compara contra el plan hecho a ojo.

## Resultados, semilla 243790

| Escenario | Atendidas, algoritmo vs a ojo | Sospechosos | Costo | Reglas rotas a ojo |
|---|---|---|---|---|
| 1. Mes normal | 900 vs 576 | 71 vs 40 | $77,070 de $80,000 | 2 |
| 2. Pocas manos | 540 vs 576 | 41 vs 40 | $47,339 de $80,000 | 2 |
| 3. Presupuesto recortado | 470 vs 432 | 37 vs 30 | $39,570 de $40,000 | 3 |

El mejor plan de los tres escenarios no rompe ninguna regla. Las gráficas de evolución de la aptitud y de las 10 variables
están en `docs/figuras/` y se regeneran con `figuras.py`, que también guarda la **tabla del mejor individuo por
generación** en CSV. `video.py` genera el **video resumen** del proceso de optimización en `docs/video/`.

![Comparación](docs/img/comparacion.png)

## Interfaz de aprendizaje

- **Ruta de uso:** elige, evoluciona, mira la evolución, revisa el plan y compara.
- **Evolución de la aptitud:** gráfica con barra para ver cualquier generación y botón para reproducirla.
- **Evolución de las variables a optimizar:** una mini gráfica por variable del mejor individuo.
- **Mapa del plan:** de qué comunidades viajan las mujeres a cada sede.
- **Calendario, jornadas con resumen de variables y aptitud, las 10 variables, reglas y mejor individuo por generación.**
- **Comunidades:** las entradas de cada comunidad, una copia de la base de conocimiento que nunca se modifica. Cambia mujeres, lengua indígena o factor de riesgo de cualquier comunidad, presiona Evolucionar y el algoritmo vuelve a planear. Por ejemplo, si Oxchuc sube a riesgo 2.5, el plan queda obligado a darle una jornada: la pone el día 15 y atiende 880 mujeres.
- **Cuaderno:** qué está pasando, por qué, una frase para decirlo, una pregunta probable y el individuo dibujado como tira de genes.

## Cómo correrlo

**Windows (PowerShell)**
```powershell
git clone https://github.com/andres-mazariegos/detecta-a-tiempo.git
cd detecta-a-tiempo
py -m pip install -r requirements.txt
py interfaz.py            # se abre http://localhost:8081
py consola.py --todos     # los tres escenarios en consola
py figuras.py             # gráficas y tabla por generación en docs/figuras
py video.py               # video resumen en docs/video
```

**Kali / Linux**
```bash
git clone https://github.com/andres-mazariegos/detecta-a-tiempo.git
cd detecta-a-tiempo
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 interfaz.py
```

## Estructura

```
detecta-a-tiempo/
├── datos.py         # base de conocimiento y entradas: comunidades, participación, costos, escenarios
├── genetico.py      # modelo, función de aptitud y algoritmo genético
├── aprendizaje.py   # textos del cuaderno
├── interfaz.py      # interfaz NiceGUI
├── consola.py       # modo consola
├── figuras.py       # gráficas de evolución y tabla del mejor por generación
├── video.py         # video resumen del proceso de optimización
├── static/          # estilo inspirado en los textiles de los Altos y fuentes Alegreya · licencia OFL
└── docs/            # capturas, figuras y salida de ejemplo
```

## Qué se puede cambiar

- **Entradas del mes, desde la interfaz:** jornadas, presupuesto, personal, registro, traductores, pruebas y días de la unidad móvil.
- **Entradas por comunidad, desde la pestaña Comunidades:** mujeres, lengua indígena y factor de riesgo de cada comunidad.
- **Parámetros del algoritmo:** población, generaciones, probabilidad de cruza, probabilidad de mutación, semilla y la estrategia de cada etapa.
- **En `datos.py`:** carreteras, factores de participación, costos y horarios del laboratorio.

## Sobre los datos

Las cifras de mujeres, lengua indígena, factor de riesgo y kilómetros son **aproximadas para la demostración**. Para uso
real se toman del Censo 2020 y de las Estadísticas de Defunciones Registradas del INEGI, y de un servicio de mapas.
La edad de 25 a 64 años es la que indica la NOM-014-SSA2-1994. El programa no diagnostica: organiza jornadas y estima
cuántas mujeres necesitarán seguimiento.

## Equipo

Carlos Andrés Mazariegos Laguna · Axel Rodrigo Cuc López · Fundamentos de Inteligencia Artificial, 7° C · UP Chiapas
