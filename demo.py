"""Demostración por consola del flujo completo."""
import sqlite3
from src.config import DB_PATH
from src import gestor_documental as g, modelo_documentos, modelo_curriculos
import pandas as pd
from src.config import DATA


def main():
    if DB_PATH.exists():
        DB_PATH.unlink()
    print("\n=== 1) Clasificación automática de un documento de mesa de partes ===")
    txt = "Por medio de la presente solicito licencia de edificación para construir una vivienda de dos pisos en la avenida Progreso."
    print(txt, "\n->", modelo_documentos.clasificar(txt))

    print("\n=== 2) Registro de trámites (prioridad + tiempo estimado + alertas) ===")
    casos = [
        ("María Quispe", "987654321", "Licencia de edificación", "Presencial", "Persona natural", 2),
        ("Don Julio Ramos", "912345678", "Copia certificada de partida", "Presencial", "Adulto mayor", 0),
        ("Bodega El Sol SAC", "956781234", "Inspección técnica de seguridad (ITSE)", "Mesa de partes virtual", "Persona jurídica", 0),
        ("Ana Torres", "934567890", "Fraccionamiento de arbitrios", "Web", "Persona natural", 0),
        ("Luis Paredes", "998877665", "Reclamo o queja de servicio", "Web", "Persona natural", 0),
    ]
    codigos = []
    for nom, tel, tipo, canal, perfil, falt in casos:
        print(f"\n• {nom} -> {tipo}")
        r = g.registrar_tramite(nom, tel, tipo, canal, perfil, falt, "SMS", dias_en_espera=3)
        codigos.append(r["codigo"])
        print(f"   prioridad={r['prioridad']} (P_alta={r['prob_alta']:.2f}) | estimado={r['dias_estimados']} d | plazo legal={r['plazo_legal']} d | riesgo error={r['prob_error']:.2f}")

    print("\n=== 3) Avance de estados (cada cambio notifica al ciudadano) ===")
    g.cambiar_estado(codigos[0], "En revisión", "Se subsanó documentación")
    g.cambiar_estado(codigos[1], "En revisión"); g.cambiar_estado(codigos[1], "En evaluación"); g.cambiar_estado(codigos[1], "Aprobado")

    print("\n=== 4) Cola priorizada para los funcionarios ===")
    print(g.cola_priorizada().to_string(index=False))
    print("\nResumen:", g.resumen())

    print("\n=== 5) Preselección de currículos (puesto: Analista de Trámite Documentario) ===")
    cv = pd.read_csv(DATA / "curriculos.csv")
    print(modelo_curriculos.rankear(cv, "Analista de Trámite Documentario", top=5).to_string(index=False))


if __name__ == "__main__":
    main()
