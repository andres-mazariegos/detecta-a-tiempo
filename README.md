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
explicación en su lengua, comunidades cubiertas, distancia promedio y días para el resultado. Todo se combina en una
**aptitud** con pesos, y cada regla rota se castiga: presupuesto, pruebas del almacén, horario, un solo lugar por día y
al menos una jornada en cada municipio de riesgo alto.

## Cómo evoluciona

Selección por **torneo** de 3, **cruza** uniforme por jornada, **mutación** por gen, se mide mejor, promedio y peor
**después de la mutación y antes de la poda**, y la **poda** deja a los mejores planes distintos. El resultado se compara
contra el plan hecho a ojo.

![Comparación](docs/img/comparacion.png)

## Interfaz de aprendizaje

- **Ruta de uso:** elige, evoluciona, mira la evolución, revisa el plan y compara.
- **Evolución de la aptitud:** gráfica con barra para ver cualquier generación y botón para reproducirla.
- **Mapa del plan:** de qué comunidades viajan las mujeres a cada sede.
- **Calendario, jornadas, las 10 variables y reglas.**
- **Comunidades:** la base de conocimiento editable en vivo. Cambia mujeres, lengua indígena o factor de riesgo de cualquier comunidad, presiona Evolucionar y el algoritmo vuelve a planear. Por ejemplo, si Oxchuc sube a riesgo 2.5, el plan queda obligado a darle una jornada.
- **Cuaderno:** qué está pasando, por qué, una frase para decirlo, una pregunta probable y el individuo dibujado como tira de genes.

## Cómo correrlo

**Windows (PowerShell)**
```powershell
git clone https://github.com/andres-mazariegos/detecta-a-tiempo.git
cd detecta-a-tiempo
py -m pip install -r requirements.txt
py interfaz.py            # se abre http://localhost:8081
py consola.py --todos     # los tres escenarios en consola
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
├── static/          # estilo inspirado en los textiles de los Altos y fuentes Alegreya · licencia OFL
└── docs/            # capturas y salida de ejemplo
```

## Qué se puede cambiar

- **Entradas del mes, desde la interfaz:** jornadas, presupuesto, personal, registro, traductores, pruebas y días de la unidad móvil.
- **Base de conocimiento, desde la pestaña Comunidades:** mujeres, lengua indígena y factor de riesgo de cada comunidad.
- **Parámetros del algoritmo:** población, generaciones, probabilidad de cruza, probabilidad de mutación y semilla.
- **En `datos.py`:** carreteras, factores de participación, costos y horarios del laboratorio.

## Sobre los datos

Las cifras de mujeres, lengua indígena, factor de riesgo y kilómetros son **aproximadas para la demostración**. Para uso
real se toman del Censo 2020 y de las Estadísticas de Defunciones Registradas del INEGI, y de un servicio de mapas.
La edad de 25 a 64 años es la que indica la NOM-014-SSA2-1994. El programa no diagnostica: organiza jornadas y estima
cuántas mujeres necesitarán seguimiento.

## Equipo

Carlos Andrés Mazariegos Laguna · Axel Rodrigo Cuc López · Fundamentos de Inteligencia Artificial, 7° C · UP Chiapas
