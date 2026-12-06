import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from motor_atlas.app import construir_app

FIX = Path(__file__).parent / "fixtures" / "contenido"
RAIZ = Path(__file__).resolve().parent.parent


class TestApp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def datos(self, atlas):
        return json.loads((self.tmp / atlas / "content" / "atlas.json").read_text(encoding="utf-8"))

    def test_genera_app_por_atlas(self):
        construir_app(FIX, self.tmp, verbose=False)
        for a in ("alfa", "beta"):
            d = self.tmp / a
            for f in ("index.html", "app/app.js", "app/styles.css", "app/d3.min.js", "content/atlas.json"):
                self.assertTrue((d / f).exists(), f"{a}/{f}")
            h = (d / "index.html").read_text(encoding="utf-8")
            self.assertNotIn("{{", h)
            self.assertIn("window.ATLAS_DATA", h)  # abre sin servidor

    def test_secciones_laminas_y_paleta(self):
        construir_app(FIX, self.tmp, verbose=False)
        alfa = self.datos("alfa")
        self.assertEqual(alfa["secciones"][0]["ejes"], ["x"])
        self.assertEqual(alfa["laminas"][0]["nodos"], ["CREA-Uno", "ESTADO-Puente"])
        self.assertIn("--por", (self.tmp / "alfa" / "content" / "paleta.css").read_text(encoding="utf-8"))
        beta = self.datos("beta")  # sin secciones: cada eje es su sección
        self.assertEqual([s["id"] for s in beta["secciones"]], ["y"])

    def test_enlaces_entre_atlas(self):
        construir_app(FIX, self.tmp, verbose=False)
        alfa = self.datos("alfa")
        self.assertEqual(alfa["externas"]["MITO-Dos"]["atlas"], ["beta"])
        self.assertIn("FUENTE-Libro", alfa["fuentes"])

    def test_cli_ambos_formatos(self):
        r = subprocess.run([sys.executable, "-m", "motor_atlas", "construir", "--contenido", str(FIX),
                            "--salida", str(self.tmp / "d"), "--formato", "ambos"], cwd=RAIZ, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        for p in ("index.html", "ecosistema.json", "alfa/index.html", "grafo/alfa/index.html"):
            self.assertTrue((self.tmp / "d" / p).exists(), p)

    def test_secciones_en_orden_con_titulo(self):
        construir_app(FIX, self.tmp, verbose=False)
        f = self.datos("alfa")["fichas"]["ESTADO-Puente"]
        self.assertEqual([t for t, _ in f["secciones"]], ["Qué", "Otra sección"])

    def test_js_de_la_plantilla_es_valido(self):
        if not shutil.which("node"):
            self.skipTest("sin node")
        r = subprocess.run(["node", "--check", str(RAIZ / "motor_atlas/plantilla/atlas-app/app.js")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
