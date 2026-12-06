"""Genera los esquemas y gráficos del informe (PNG en docs/diagramas)."""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd

from .config import DATA, DIAGRAMAS, REPORTES

AZUL, CELESTE, VERDE, NARANJA, GRIS = "#12306b", "#dbe7ff", "#d8f0e0", "#ffe7c2", "#eceff5"


def _caja(ax, x, y, w, h, txt, color=CELESTE, fs=9, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=color, ec=AZUL, lw=1.4))
    ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs, weight="bold" if bold else "normal", wrap=True)


def _flecha(ax, x1, y1, x2, y2):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=AZUL, lw=1.6))


def arquitectura():
    fig, ax = plt.subplots(figsize=(12, 6.2)); ax.set_xlim(0, 12); ax.set_ylim(0, 6.2); ax.axis("off")
    ax.text(6, 5.95, "Arquitectura del sistema – Municipalidad Provincial de Yau", ha="center", fontsize=13, weight="bold", color=AZUL)
    _caja(ax, 0.2, 4.2, 2.4, 1.1, "CIUDADANO\nMesa de partes presencial\n/ virtual / web", GRIS)
    _caja(ax, 0.2, 2.4, 2.4, 1.1, "FUNCIONARIOS\nPanel y cola priorizada", GRIS)
    _caja(ax, 0.2, 0.6, 2.4, 1.1, "RR.HH.\nPostulaciones (CV)", GRIS)
    _caja(ax, 3.4, 2.0, 2.6, 2.6, "APLICACIÓN WEB\n(Flask)\n\nRegistro · Consulta\nPanel · Selección CV", CELESTE, 10, True)
    _caja(ax, 6.9, 4.3, 2.7, 1.0, "IA 1 · Clasificador de\ndocumentos (TF-IDF + LogReg)", VERDE)
    _caja(ax, 6.9, 3.0, 2.7, 1.0, "IA 2 · Priorización, tiempo y\nriesgo de error (RF / GBR)", VERDE)
    _caja(ax, 6.9, 1.7, 2.7, 1.0, "IA 3 · Selección de CV\n(anonimización + TF-IDF + GBC)", VERDE)
    _caja(ax, 6.9, 0.4, 2.7, 1.0, "Reglas de negocio\n(escalamiento por plazo legal)", NARANJA)
    _caja(ax, 10.1, 3.0, 1.8, 1.8, "BASE DE DATOS\nSQLite / PostgreSQL\n\ntrámites · historial\nnotificaciones", GRIS, 9, True)
    _caja(ax, 10.1, 0.6, 1.8, 1.4, "ALERTAS al ciudadano\nSMS · correo\nWhatsApp", NARANJA, 9, True)
    for y in (4.8, 3.5, 2.2, 0.9):
        _flecha(ax, 6.0, 3.3, 6.9, y)
    _flecha(ax, 2.6, 4.75, 3.4, 4.0); _flecha(ax, 2.6, 2.95, 3.4, 3.3); _flecha(ax, 2.6, 1.15, 3.4, 2.5)
    _flecha(ax, 9.6, 3.5, 10.1, 3.7); _flecha(ax, 11.0, 3.0, 11.0, 2.0); _flecha(ax, 9.6, 0.9, 10.1, 1.1)
    fig.savefig(DIAGRAMAS / "01_arquitectura.png", dpi=150, bbox_inches="tight"); plt.close(fig)


def flujo_estados():
    fig, ax = plt.subplots(figsize=(12, 4.4)); ax.set_xlim(0, 12); ax.set_ylim(0, 4.4); ax.axis("off")
    ax.text(6, 4.15, "Flujo del trámite y alertas al ciudadano", ha="center", fontsize=13, weight="bold", color=AZUL)
    pos = {"Recibido": (0.2, 2.2), "En revisión": (2.6, 2.2), "En evaluación": (5.0, 2.2), "Aprobado": (7.4, 2.2),
           "Entregado": (9.8, 2.2), "Observado": (2.6, 0.5), "Rechazado": (5.0, 0.5)}
    col = {"Aprobado": VERDE, "Entregado": VERDE, "Observado": NARANJA, "Rechazado": "#f8d0d0"}
    for k, (x, y) in pos.items():
        _caja(ax, x, y, 1.9, 0.9, k, col.get(k, CELESTE), 10, True)
    for a, b in [("Recibido", "En revisión"), ("En revisión", "En evaluación"), ("En evaluación", "Aprobado"), ("Aprobado", "Entregado")]:
        _flecha(ax, pos[a][0] + 1.9, pos[a][1] + 0.45, pos[b][0], pos[b][1] + 0.45)
    _flecha(ax, 3.3, 2.2, 3.3, 1.4); _flecha(ax, 3.9, 1.4, 3.9, 2.2)
    _flecha(ax, 4.5, 0.95, 5.0, 0.95); _flecha(ax, 5.9, 2.2, 5.9, 1.4)
    ax.text(0.2, 1.3, "Cada cambio de estado\ndispara una alerta (SMS/correo)\ny queda en el historial.", fontsize=9, color=AZUL)
    ax.text(7.4, 0.9, "IA: estima prioridad y plazo al registrar;\nsi el plazo estimado supera el legal,\nescala la prioridad y alerta.", fontsize=9, color=AZUL)
    fig.savefig(DIAGRAMAS / "02_flujo_estados.png", dpi=150, bbox_inches="tight"); plt.close(fig)


def pipeline_ml():
    fig, ax = plt.subplots(figsize=(12, 3.6)); ax.set_xlim(0, 12); ax.set_ylim(0, 3.6); ax.axis("off")
    ax.text(6, 3.4, "Pipeline de Machine Learning (aplicado a los tres modelos)", ha="center", fontsize=13, weight="bold", color=AZUL)
    pasos = ["1. Datos\nhistóricos", "2. Limpieza y\nanonimización", "3. Variables\n(One-Hot, TF-IDF)", "4. Entrenamiento\n(80 % / 20 %)", "5. Evaluación\n(métricas + CV)", "6. Despliegue y\nreentrenamiento"]
    for i, p in enumerate(pasos):
        _caja(ax, 0.2 + i * 1.95, 1.2, 1.7, 1.2, p, [GRIS, NARANJA, CELESTE, VERDE, VERDE, GRIS][i], 9, True)
        if i < len(pasos) - 1:
            _flecha(ax, 1.9 + i * 1.95, 1.8, 2.15 + i * 1.95, 1.8)
    ax.text(6, 0.5, "Retroalimentación: correcciones del personal + encuestas ciudadanas → nuevo dataset → reentrenamiento mensual", ha="center", fontsize=9.5, color=AZUL)
    fig.savefig(DIAGRAMAS / "03_pipeline_ml.png", dpi=150, bbox_inches="tight"); plt.close(fig)


def graficos_metricas():
    m = json.loads((REPORTES / "metricas_tramites.json").read_text())
    cm = np.array(m["prioridad"]["matriz_confusion"]); lab = ["Alta", "Media", "Baja"]
    fig, ax = plt.subplots(figsize=(5, 4.2)); im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(3), lab); ax.set_yticks(range(3), lab); ax.set_xlabel("Predicho"); ax.set_ylabel("Real")
    for i in range(3):
        for j in range(3):
            ax.text(j, i, cm[i, j], ha="center", va="center", color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set_title("Matriz de confusión – prioridad"); fig.colorbar(im); fig.savefig(DIAGRAMAS / "04_matriz_confusion.png", dpi=150, bbox_inches="tight"); plt.close(fig)

    imp = pd.read_csv(REPORTES / "importancia_variables_prioridad.csv", index_col=0)["importancia"]
    top = imp.head(10)[::-1]
    fig, ax = plt.subplots(figsize=(7, 4.2)); ax.barh(top.index, top.values, color=AZUL)
    ax.set_title("Variables más influyentes en la prioridad"); fig.savefig(DIAGRAMAS / "05_importancia_variables.png", dpi=150, bbox_inches="tight"); plt.close(fig)

    df = pd.read_csv(DATA / "tramites_historicos.csv")
    r = df.groupby("tipo_tramite").agg(retraso=("retraso", "mean")).sort_values("retraso")
    fig, ax = plt.subplots(figsize=(8, 4.8)); ax.barh(r.index, r["retraso"] * 100, color="#c0392b")
    ax.set_xlabel("% de trámites que superan el plazo legal"); ax.set_title("Trámites con más retrasos (datos simulados)")
    fig.savefig(DIAGRAMAS / "06_retrasos_por_tramite.png", dpi=150, bbox_inches="tight"); plt.close(fig)


def generar_todos():
    arquitectura(); flujo_estados(); pipeline_ml(); graficos_metricas()
    print("✔ Diagramas guardados en", DIAGRAMAS)

if __name__ == "__main__":
    generar_todos()
