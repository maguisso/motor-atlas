import argparse
import sys
from pathlib import Path

from .construir import ErrorMotor, cargar_validador, construir


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m motor_atlas")
    sub = ap.add_subparsers(dest="orden", required=True)

    c = sub.add_parser("construir", help="genera la web de cada atlas")
    c.add_argument("--contenido", required=True, help="raíz de ecosistema-conocimiento")
    c.add_argument("--salida", default="dist")
    c.add_argument("--atlas", action="append", help="solo este atlas (repetible)")
    c.add_argument("--formato", choices=["app", "grafo", "ambos"], default="app",
                   help="app: web de varias páginas (por defecto); grafo: grafo navegable D3 de la plantilla maestra; "
                        "ambos: app en <salida>/<atlas>/ y grafo en <salida>/grafo/<atlas>/")
    c.add_argument("--cdn", action="store_true", help="grafo: cargar D3 desde CDN en vez de incrustarlo")
    c.add_argument("--forzar", action="store_true", help="grafo: construir aunque haya errores de validación")

    v = sub.add_parser("validar", help="solo valida el contenido")
    v.add_argument("--contenido", required=True)

    a = ap.parse_args(argv)
    try:
        if a.orden == "validar":
            val = cargar_validador(Path(a.contenido).resolve())
            return val.main([a.contenido])
        salida = Path(a.salida)
        if a.formato in ("grafo", "ambos"):
            destino = salida / "grafo" if a.formato == "ambos" else salida
            construir(a.contenido, destino, solo=a.atlas, offline=not a.cdn, forzar=a.forzar)
        if a.formato in ("app", "ambos"):
            from .app import construir_app
            construir_app(a.contenido, salida, solo=a.atlas)
            if not a.atlas:
                from .construir import escribir_portal
                ruta = Path(a.contenido).resolve()
                val = cargar_validador(ruta)
                escribir_portal(val.cargar(ruta), val, ruta, salida)
        return 0
    except ErrorMotor as e:
        print(f"ERROR  {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
