"""Configuración general del proyecto (rutas y constantes)."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATA = RAIZ / "data"
MODELOS = RAIZ / "modelos"
REPORTES = RAIZ / "reportes"
DIAGRAMAS = RAIZ / "docs" / "diagramas"
for _p in (DATA, MODELOS, REPORTES, DIAGRAMAS):
    _p.mkdir(parents=True, exist_ok=True)

SEMILLA = 42
DB_PATH = DATA / "municipalidad.db"

# Catálogo de trámites (simulado, inspirado en un TUPA municipal)
# tipo: (área, días base de atención, n.º documentos requeridos, crítico, plazo legal en días, tasa en S/)
CATALOGO = {
    "Licencia de funcionamiento": ("Rentas y Comercio", 12, 6, 0, 15, 180.0),
    "Licencia de edificación": ("Obras y Desarrollo Urbano", 25, 9, 0, 30, 420.0),
    "Certificado de zonificación": ("Obras y Desarrollo Urbano", 8, 4, 0, 10, 60.0),
    "Inspección técnica de seguridad (ITSE)": ("Defensa Civil", 10, 5, 1, 10, 150.0),
    "Copia certificada de partida": ("Registro Civil", 2, 2, 0, 5, 15.0),
    "Constancia de posesión": ("Obras y Desarrollo Urbano", 15, 7, 0, 30, 95.0),
    "Fraccionamiento de arbitrios": ("Rentas y Comercio", 5, 3, 0, 10, 25.0),
    "Permiso para eventos": ("Rentas y Comercio", 6, 4, 0, 8, 70.0),
    "Registro de vehículo menor": ("Transporte", 9, 6, 0, 15, 110.0),
    "Reclamo o queja de servicio": ("Atención al Ciudadano", 7, 3, 1, 15, 0.0),
    "Acceso a información pública": ("Transparencia", 7, 2, 1, 10, 0.0),
}
ESTADOS = ["Recibido", "En revisión", "Observado", "En evaluación", "Aprobado", "Rechazado", "Entregado"]
TRANSICIONES = {
    "Recibido": ["En revisión", "Observado"],
    "En revisión": ["Observado", "En evaluación", "Rechazado"],
    "Observado": ["En revisión", "Rechazado"],
    "En evaluación": ["Aprobado", "Rechazado", "Observado"],
    "Aprobado": ["Entregado"],
    "Rechazado": [],
    "Entregado": [],
}
