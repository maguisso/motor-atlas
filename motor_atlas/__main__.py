import argparse
import sys

from .construir import ErrorMotor, cargar_validador, construir


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m motor_atlas")
    sub = ap.add_subparsers(dest="orden", required=True)

    c = sub.add_parser("construir", help="genera JSON + web D3 por atlas")
    c.add_argument("--contenido", required=True, help="raíz de ecosistema-conocimiento")
    c.add_argument("--salida", default="dist")
    c.add_argument("--atlas", action="append", help="solo este atlas (repetible)")
    c.add_argument("--cdn", action="store_true", help="cargar D3 desde CDN en vez de incrustarlo")
    c.add_argument("--forzar", action="store_true", help="construir aunque haya errores de validación")

    v = sub.add_parser("validar", help="solo valida el contenido")
    v.add_argument("--contenido", required=True)

    a = ap.parse_args(argv)
    try:
        if a.orden == "validar":
            from pathlib import Path
            val = cargar_validador(Path(a.contenido).resolve())
            return val.main([a.contenido])
        construir(a.contenido, a.salida, solo=a.atlas, offline=not a.cdn, forzar=a.forzar)
        return 0
    except ErrorMotor as e:
        print(f"ERROR  {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
