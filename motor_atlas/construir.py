"""Construye un JSON y una web D3 navegable por cada atlas del ecosistema.

El motor no define qué es una ficha válida: eso lo define el repo de
contenido (ecosistema.yaml + schema/validar.py). El motor lo importa desde
allí, para que contenido y motor no puedan desincronizarse.
"""
from __future__ import annotations

import html
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PLANTILLA = AQUI / "plantilla" / "grafo-navegable.html"
PARCHE = AQUI / "plantilla" / "parche-ecosistema.js"
PORTAL = AQUI / "plantilla" / "portal.html"
D3 = AQUI / "vendor" / "d3-7.9.0.min.js"
D3_CDN = '<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.9.0/d3.min.js"></script>'
FULL_VACIO = 'const FULL = {"nodes": [], "links": []};'
SCHEMA_SOPORTADAS = {1}


class ErrorMotor(Exception):
    pass


# ---------------------------------------------------------------- contrato

def cargar_validador(contenido: Path):
    ruta = contenido / "schema" / "validar.py"
    if not ruta.exists():
        raise ErrorMotor(f"No encuentro {ruta}. ¿Es --contenido la raíz de ecosistema-conocimiento?")
    spec = importlib.util.spec_from_file_location("validar_ecosistema", ruta)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # dataclasses lo necesita
    spec.loader.exec_module(mod)
    if mod.SCHEMA_VERSION not in SCHEMA_SOPORTADAS:
        raise ErrorMotor(
            f"El contenido usa schema_version {mod.SCHEMA_VERSION}; este motor soporta {sorted(SCHEMA_SOPORTADAS)}"
        )
    return mod


# ---------------------------------------------------------------- datos

def _campos_panel(ficha, mapa: dict, normalizar) -> dict:
    campos = {"que": [], "contexto": [], "concepto": [], "definicion": []}
    sobrantes = []
    for enc, txt in ficha.secciones:
        if not txt:
            continue
        destino = mapa.get(normalizar(enc))
        if destino in campos:
            campos[destino].append(txt)
        else:
            sobrantes.append(f"### {enc}\n{txt}")
    campos["concepto"].extend(sobrantes)
    return {k: ("\n\n".join(v) if v else None) for k, v in campos.items()}


def datos_atlas(corpus, val, atlas_id: str) -> tuple[dict, dict]:
    at = corpus.atlas[atlas_id]
    mapa = {val.normalizar(k): v for k, v in (corpus.config.get("secciones") or {}).items()}
    fichas = corpus.fichas_de(atlas_id)
    ids_atlas = {f.id for f in fichas}

    fuentes_citadas: list[str] = []
    if at.datos.get("incluir_fuentes", True):
        for f in fichas:
            for fu in val.as_list(f.get("fuentes")):
                fu = val.limpiar_enlace(fu)
                if fu in corpus.fichas and fu not in ids_atlas and fu not in fuentes_citadas:
                    fuentes_citadas.append(fu)
    fuentes_citadas.sort()
    ids_grafo = ids_atlas | set(fuentes_citadas)

    nodes, links = [], []
    orden_ejes = [e for e in at.ejes if isinstance(e, dict)]
    por_eje: dict[str, list] = {e["id"]: [] for e in orden_ejes}
    for f in fichas:
        por_eje.setdefault(corpus.eje_de(f, atlas_id), []).append(f)

    def nodo_concepto(f, conectado_extra=()):
        conectado = [c for c in f.conectado if c in ids_grafo and c != f.id]
        for c in conectado_extra:
            if c in ids_grafo and c not in conectado:
                conectado.append(c)
        n = {
            "id": f.id,
            "label": str(f.get("label") or f.id),
            "short": str(f.get("short") or f.get("label") or f.id),
            "type": "concept",
            "categoria": str(f.get("categoria") or ""),
        }
        n.update(_campos_panel(f, mapa, val.normalizar))
        n["conectado"] = conectado
        if f.get("estado") and f.get("estado") != "completo":
            n["estado"] = f.get("estado")
        return n

    def nodo_eje(eid, label, categoria, n, eje=None):
        eje = eje or {}
        return {
            "id": f"AXIS::{eid}", "label": label, "type": "axis",
            "categoria": categoria or f"Eje del Atlas — agrupa {n} conceptos.",
            "que": eje.get("que"), "contexto": eje.get("contexto"),
            "concepto": eje.get("concepto"), "definicion": None, "conectado": [],
        }

    for e in orden_ejes:
        hijos = sorted(por_eje.get(e["id"], []), key=lambda f: f.id)
        if not hijos:
            continue
        nodes.append(nodo_eje(e["id"], e["label"], e.get("categoria"), len(hijos), e))
        for f in hijos:
            fu = [val.limpiar_enlace(x) for x in val.as_list(f.get("fuentes"))]
            nodes.append(nodo_concepto(f, fu))
            links.append({"source": f"AXIS::{e['id']}", "target": f.id})

    if fuentes_citadas:
        nodes.append(nodo_eje("__fuentes__", "Fuentes", "Las fuentes que citan las fichas de este atlas.", len(fuentes_citadas)))
        for fid in fuentes_citadas:
            nodes.append(nodo_concepto(corpus.fichas[fid]))
            links.append({"source": "AXIS::__fuentes__", "target": fid})

    # ---- lo que queda fuera de este atlas pero es parte del ecosistema
    externos: dict[str, dict] = {}
    otros_atlas: dict[str, list] = {}
    for f in fichas:
        otros = [a for a in val.as_list(f.get("atlas")) if a != atlas_id and a in corpus.atlas]
        if otros:
            otros_atlas[f.id] = otros
        referidos = list(f.conectado) + list(f.enlaces_cuerpo) + [val.limpiar_enlace(x) for x in val.as_list(f.get("fuentes"))]
        for r in referidos:
            if r in ids_grafo or r not in corpus.fichas or r in externos:
                continue
            destino = corpus.fichas[r]
            sus_atlas = [a for a in val.as_list(destino.get("atlas")) if a in corpus.atlas]
            externos[r] = {
                "label": str(destino.get("label") or r),
                "atlas": sus_atlas[0] if sus_atlas else None,
            }
    externos_de = {}
    for f in fichas:
        lst = [c for c in f.conectado if c in externos]
        if lst:
            externos_de[f.id] = lst

    full = {"nodes": nodes, "links": links}
    eco = {
        "atlas": atlas_id,
        "titulos": {a: str(corpus.atlas[a].datos.get("nombre") or a) for a in sorted(corpus.atlas)},
        "externos": dict(sorted(externos.items())),
        "externosDe": externos_de,
        "otrosAtlas": otros_atlas,
    }
    return full, eco


# ---------------------------------------------------------------- html

def _json_en_script(obj) -> str:
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return s.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def _sustituir_una_vez(texto: str, viejo: str, nuevo: str, que: str) -> str:
    n = texto.count(viejo)
    if n != 1:
        raise ErrorMotor(f"La plantilla cambió: esperaba 1 vez '{que}' y hay {n}. Revisa motor_atlas/plantilla.")
    return texto.replace(viejo, nuevo)


def render_html(at_datos: dict, full: dict, eco: dict, offline: bool = True) -> str:
    h = PLANTILLA.read_text(encoding="utf-8")
    proyecto = html.escape(str(at_datos.get("nombre") or at_datos["id"]))
    hub = str(at_datos.get("hub") or proyecto).replace("\\", "\\\\").replace("'", "\\'")
    h = _sustituir_una_vez(h, FULL_VACIO,
                           f"const FULL = {_json_en_script(full)};\nconst ECOSISTEMA = {_json_en_script(eco)};",
                           "const FULL vacío")
    h = h.replace("{{PROJECT}}", proyecto).replace("{{HUB_LABEL}}", hub)
    if offline:
        d3 = D3.read_text(encoding="utf-8").replace("</script", "<\\/script")
        h = _sustituir_una_vez(h, D3_CDN, f"<script>{d3}</script>", "script de D3 desde CDN")
    paleta = at_datos.get("paleta") or {}
    if paleta:
        css = ";".join(f"{k}:{v}" for k, v in paleta.items() if re.fullmatch(r"--[\w-]+", str(k)))
        h = _sustituir_una_vez(h, "</head>", f"<style>:root{{{css}}}</style>\n</head>", "</head>")
    parche = PARCHE.read_text(encoding="utf-8")
    i = h.rfind("</script>")
    h = h[:i] + "\n" + parche + "\n" + h[i:]
    if "{{" in h and re.search(r"\{\{(PROJECT|HUB_LABEL|FULL_DATA_JSON)\}\}", h.replace("// {{FULL_DATA_JSON}}", "")):
        raise ErrorMotor("Quedan marcadores {{…}} sin sustituir")
    return h


def verificar_html(h: str) -> list[str]:
    """Paso 4 de grafo-navegable-d3: sintaxis + clic en eje abre el panel."""
    problemas = []
    scripts = re.findall(r"<script>(.*?)</script>", h, flags=re.DOTALL)
    principal = max(scripts, key=lambda s: ("const FULL" in s, len(s))) if scripts else ""
    if not re.search(r"d\.type === 'axis'\)\s*\{\s*toggleAxis\(d\);\s*openPanel\(d\);", principal):
        problemas.append("el clic en un nodo-eje no llama a openPanel(d)")
    if shutil.which("node"):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as t:
            t.write(principal)
        r = subprocess.run(["node", "--check", t.name], capture_output=True, text=True)
        Path(t.name).unlink(missing_ok=True)
        if r.returncode != 0:
            problemas.append("node --check: " + (r.stderr.strip().splitlines() or ["error"])[-1])
    return problemas


# ---------------------------------------------------------------- portal

def render_portal(corpus, val, resumen: list[dict]) -> str:
    filas = []
    for r in resumen:
        enlace = f'<a href="{html.escape(r["id"])}/index.html">{html.escape(r["nombre"])}</a>' if r["fichas"] else html.escape(r["nombre"])
        filas.append(
            f'<li class="atlas"><div class="t">{enlace}</div>'
            f'<div class="d">{html.escape(r["titulo"])}</div>'
            f'<div class="n">{r["fichas"]} fichas · {r["ejes"]} ejes</div></li>'
        )
    ids = [r["id"] for r in resumen]
    cab = "".join(f"<th>{html.escape(a)}</th>" for a in ids)
    cuerpo = []
    for a in ids:
        celdas = []
        for b in ids:
            if a == b:
                celdas.append("<td class='diag'>·</td>")
                continue
            n = sum(1 for f in corpus.fichas.values()
                    if {a, b} <= set(map(str, val.as_list(f.get("atlas")))))
            celdas.append(f"<td>{n or ''}</td>")
        cuerpo.append(f"<tr><th>{html.escape(a)}</th>{''.join(celdas)}</tr>")
    p = PORTAL.read_text(encoding="utf-8")
    return (p.replace("{{ATLAS}}", "\n".join(filas))
             .replace("{{CAB}}", cab)
             .replace("{{MATRIZ}}", "\n".join(cuerpo)))


# ---------------------------------------------------------------- orquestación

def construir(contenido, salida, solo=None, offline=True, forzar=False, verbose=True) -> dict:
    contenido, salida = Path(contenido).resolve(), Path(salida).resolve()
    val = cargar_validador(contenido)
    corpus = val.cargar(contenido)
    log = print if verbose else (lambda *a, **k: None)
    for w in corpus.avisos:
        log(f"aviso  {w}")
    if corpus.errores:
        for e in corpus.errores:
            log(f"ERROR  {e}")
        if not forzar:
            raise ErrorMotor(f"{len(corpus.errores)} errores de validación: no construyo nada")

    salida.mkdir(parents=True, exist_ok=True)
    resumen = []
    for aid in sorted(corpus.atlas):
        if solo and aid not in solo:
            continue
        at = corpus.atlas[aid]
        full, eco = datos_atlas(corpus, val, aid)
        n_fichas = len(corpus.fichas_de(aid))
        resumen.append({
            "id": aid, "nombre": str(at.datos.get("nombre") or aid),
            "titulo": str(at.datos.get("titulo") or ""), "fichas": n_fichas,
            "ejes": sum(1 for n in full["nodes"] if n["type"] == "axis"),
        })
        if not n_fichas:
            log(f"atlas {aid}: sin fichas, no genero web")
            continue
        h = render_html(at.datos, full, eco, offline=offline)
        problemas = verificar_html(h)
        if problemas:
            raise ErrorMotor(f"atlas {aid}: " + "; ".join(problemas))
        d = salida / aid
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(h, encoding="utf-8")
        (d / "data.json").write_text(json.dumps({"FULL": full, "ECOSISTEMA": eco}, ensure_ascii=False, indent=1), encoding="utf-8")
        log(f"atlas {aid}: {n_fichas} fichas → {d / 'index.html'}")

    if not solo:
        escribir_portal(corpus, val, contenido, salida, resumen)
    return {"atlas": resumen, "errores": corpus.errores, "avisos": corpus.avisos}


def resumen_atlas(corpus, val) -> list[dict]:
    out = []
    for aid in sorted(corpus.atlas):
        at = corpus.atlas[aid]
        ejes_con_fichas = {corpus.eje_de(f, aid) for f in corpus.fichas_de(aid)}
        out.append({
            "id": aid, "nombre": str(at.datos.get("nombre") or aid),
            "titulo": str(at.datos.get("titulo") or ""), "fichas": len(corpus.fichas_de(aid)),
            "ejes": sum(1 for e in at.ejes if isinstance(e, dict) and e.get("id") in ejes_con_fichas),
        })
    return out


def escribir_portal(corpus, val, contenido: Path, salida: Path, resumen=None) -> None:
    """Portal (index.html con todos los atlas y la matriz de puentes) + ecosistema.json."""
    resumen = resumen or resumen_atlas(corpus, val)
    salida.mkdir(parents=True, exist_ok=True)
    (salida / "index.html").write_text(render_portal(corpus, val, resumen), encoding="utf-8")
    inf = val.informe(corpus)
    eco_json = {
        "schema_version": val.SCHEMA_VERSION,
        "atlas": resumen,
        "puentes": inf["puentes"],
        "fichas": [
            {k: f.meta.get(k) for k in ("id", "label", "short", "tipo", "categoria", "atlas", "ejes", "fuentes", "estado")}
            | {"conectado": f.conectado, "ruta": str(f.ruta.relative_to(contenido))}
            for f in sorted(corpus.fichas.values(), key=lambda f: f.id)
        ],
    }
    (salida / "ecosistema.json").write_text(json.dumps(eco_json, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
