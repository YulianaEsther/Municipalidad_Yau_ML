"""Punto de entrada. Uso:  python main.py [todo | datos | entrenar | demo | diagramas | web]"""
import sys
from src import generar_datos, modelo_tramites, modelo_documentos, modelo_curriculos, diagramas


def entrenar():
    modelo_tramites.entrenar(verbose=False)
    print("Trámites: modelos de prioridad, tiempo y error entrenados (ver reportes/metricas_tramites.json)")
    modelo_documentos.entrenar()
    modelo_curriculos.entrenar()


def main(cmd="todo"):
    if cmd in ("datos", "todo"):
        generar_datos.generar_todo()
    if cmd in ("entrenar", "todo"):
        entrenar()
    if cmd in ("diagramas", "todo"):
        diagramas.generar_todos()
    if cmd in ("demo", "todo"):
        import demo; demo.main()
    if cmd == "web":
        from src.app import ejecutar; ejecutar()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "todo")
