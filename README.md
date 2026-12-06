# Sistema automatizado de gestión documental y selección de currículos con Machine Learning
**Municipalidad Provincial de Yau – Trabajo final, Taller de Desarrollo de Aplicaciones con Machine Learning (SENATI)**

## Cómo ejecutarlo en Visual Studio Code
1. Abre la carpeta `MUNICIPALIDAD_YAU_ML` (Archivo → Abrir carpeta).
2. Terminal → Nueva terminal y crea el entorno virtual:
   - Windows: `python -m venv .venv` y luego `.venv\Scripts\activate`
   - Linux/Mac: `python3 -m venv .venv && source .venv/bin/activate`
3. `pip install -r requirements.txt`
4. `python main.py todo` → genera datos, entrena los modelos, crea los diagramas y corre la demo.
5. `python main.py web` → abre http://127.0.0.1:5000 (panel, registro, consulta ciudadana, selección de CV).

## Estructura
| Archivo | Función |
|---|---|
| `src/generar_datos.py` | Datasets simulados (trámites, documentos de texto, currículos) |
| `src/modelo_tramites.py` | Prioridad (Random Forest), tiempo estimado (Gradient Boosting), riesgo de error documental |
| `src/modelo_documentos.py` | Clasificación de documentos por TF-IDF + Regresión Logística |
| `src/modelo_curriculos.py` | Anonimización, similitud TF-IDF y clasificador para preselección de CV |
| `src/gestor_documental.py` | Base de datos SQLite, flujo de estados, cola priorizada |
| `src/notificaciones.py` | Alertas al ciudadano (simuladas y auditables) |
| `src/app.py` | Aplicación web Flask |
| `src/diagramas.py` | Esquemas y gráficos para el informe |
| `demo.py`, `main.py` | Demostración y punto de entrada |

> Los datos son **simulados**: en la municipalidad real se reemplazan por el historial exportado del trámite documentario.
