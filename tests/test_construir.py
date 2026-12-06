import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from motor_atlas.construir import ErrorMotor, PLANTILLA, construir, verificar_html

FIX = Path(__file__).parent / "fixtures" / "contenido"


def eco_de(html):
    return json.loads(re.search(r"const ECOSISTEMA = (\{.*?\});\n", html).group(1))


class TestConstruir(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_construye_cada_atlas_y_el_portal(self):
        r = construir(FIX, self.tmp / "dist", verbose=False)
        self.assertEqual(r["errores"], [])
        for a in ("alfa", "beta"):
            h = (self.tmp / "dist" / a / "index.html").read_text(encoding="utf-8")
            self.assertEqual(verificar_html(h), [])
            self.assertNotIn("{{PROJECT}}", h)
            self.assertNotIn("cdnjs.cloudflare.com", h)  # D3 incrustado: funciona offline
        self.assertTrue((self.tmp / "dist" / "index.html").exists())
        eco = json.loads((self.tmp / "dist" / "ecosistema.json").read_text(encoding="utf-8"))
        self.assertEqual(eco["puentes"], ["ESTADO-Puente"])

    def test_enlaces_entre_atlas(self):
        construir(FIX, self.tmp / "dist", verbose=False)
        datos = json.loads((self.tmp / "dist" / "alfa" / "data.json").read_text(encoding="utf-8"))
        full, eco = datos["FULL"], datos["ECOSISTEMA"]
        ids = {n["id"] for n in full["nodes"]}
        self.assertIn("FUENTE-Libro", ids)          # eje automático de fuentes
        self.assertNotIn("MITO-Dos", ids)            # vive en beta
        self.assertEqual(eco["externos"]["MITO-Dos"]["atlas"], "beta")
        self.assertEqual(eco["externosDe"]["CREA-Uno"], ["MITO-Dos"])
        self.assertEqual(eco["otrosAtlas"]["ESTADO-Puente"], ["beta"])
        uno = next(n for n in full["nodes"] if n["id"] == "CREA-Uno")
        self.assertEqual(sorted(uno["conectado"]), ["ESTADO-Puente", "FUENTE-Libro"])
        puente = next(n for n in full["nodes"] if n["id"] == "ESTADO-Puente")
        self.assertIn("### OTRA SECCIÓN", puente["concepto"])
        eje = next(n for n in full["nodes"] if n["id"] == "AXIS::x")
        self.assertEqual(eje["que"], "Texto del eje.")

    def test_enlace_roto_bloquea(self):
        copia = self.tmp / "c"
        shutil.copytree(FIX, copia)
        p = copia / "fichas" / "crea" / "CREA-Uno.md"
        p.write_text(p.read_text(encoding="utf-8").replace("[ESTADO-Puente]", "[ESTADO-No-existe]"), encoding="utf-8")
        with self.assertRaises(ErrorMotor):
            construir(copia, self.tmp / "dist", verbose=False)

    def test_id_distinto_del_archivo_bloquea(self):
        copia = self.tmp / "c"
        shutil.copytree(FIX, copia)
        p = copia / "fichas" / "mito" / "MITO-Dos.md"
        p.rename(p.with_name("MITO-Renombrado.md"))
        with self.assertRaises(ErrorMotor):
            construir(copia, self.tmp / "dist", verbose=False)

    def test_la_plantilla_maestra_trae_el_fix_del_eje(self):
        self.assertEqual(verificar_html(PLANTILLA.read_text(encoding="utf-8")), [])


if __name__ == "__main__":
    unittest.main()
