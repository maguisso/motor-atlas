"""Formato «atlas-app» (por defecto desde v0.2): web de varias páginas al estilo del Atlas del poder.

Sale por atlas:
  <salida>/<atlas>/index.html
  <salida>/<atlas>/app/app.js, app/styles.css      (plantilla común, idéntica en todos)
  <salida>/<atlas>/content/atlas.json               (el contenido de ese atlas)

La plantilla no sabe nada de ningún atlas: todo sale de atlas.json, que se
construye a partir de las fichas y de atlas/<id>.yaml (nombre, descripcion,
paleta, secciones). Si el yaml no define `secciones`, cada eje es su propia sección.
"""
from __future__ import annotations
import json, re, shutil
from pathlib import Path
from .construir import cargar_validador, _campos_panel, _json_en_script, ErrorMotor, D3

PLANTILLA = Path(__file__).parent / "plantilla" / "atlas-app"


TITULOS = {
    "QUE": "Qué", "QUE ES": "Qué", "CONTEXTO": "Contexto", "CONCEPTO": "Concepto", "CONCEPTO TRATADO": "Concepto",
    "DEFINICION": "Definición", "ARGUMENTO": "Argumento", "MECANISMO": "Mecanismo", "CASOS Y EJEMPLOS": "Casos y ejemplos",
    "CITAS": "Citas", "CITAS VERIFICADAS": "Citas verificadas", "DATOS": "Datos", "TENSIONES Y CRITICAS": "Tensiones y críticas",
    "CRUCES": "Cruces", "PRACTICA": "Práctica", "PREGUNTAS": "Preguntas", "IDEAS CLAVE": "Ideas clave",
    "DESARROLLO": "Desarrollo", "EJEMPLOS": "Ejemplos", "TENSIONES": "Tensiones",
}


def _titulo_seccion(enc: str) -> str:
    import unicodedata
    n = "".join(c for c in unicodedata.normalize("NFD", enc) if unicodedata.category(c) != "Mn").upper().strip()
    return TITULOS.get(n) or (enc[:1].upper() + enc[1:].lower() if enc.isupper() else enc)


def _f(v):
    return None if v is None else str(v)


def datos_app(corpus, val, atlas_id: str) -> dict:
    at = corpus.atlas[atlas_id]
    d = at.datos
    mapa = {val.normalizar(k): v for k, v in (corpus.config.get("secciones") or {}).items()}
    fichas = corpus.fichas_de(atlas_id)
    ids = {f.id for f in fichas}

    ejes = []
    por_eje: dict[str, list] = {}
    for f in fichas:
        por_eje.setdefault(corpus.eje_de(f, atlas_id), []).append(f)
    for e in d.get("ejes") or []:
        if not isinstance(e, dict):
            continue
        hijos = sorted(por_eje.get(e["id"], []), key=lambda f: str(f.get("label") or f.id).lower())
        ejes.append({
            "id": e["id"], "label": e["label"], "categoria": _f(e.get("categoria")),
            "que": _f(e.get("que")), "contexto": _f(e.get("contexto")),
            "fichas": [f.id for f in hijos],
        })

    def ficha_json(f, eje=None):
        o = {
            "id": f.id, "label": str(f.get("label") or f.id), "short": str(f.get("short") or f.get("label") or f.id),
            "tipo": _f(f.get("tipo")), "categoria": str(f.get("categoria") or ""),
            "estado": _f(f.get("estado")), "eje": eje,
            "atlas": [a for a in val.as_list(f.get("atlas"))],
            "conectado": [c for c in f.conectado if c != f.id],
            "fuentes": [val.limpiar_enlace(x) for x in val.as_list(f.get("fuentes"))],
        }
        o.update(_campos_panel(f, mapa, val.normalizar))
        # todas las secciones del cuerpo, en el orden del archivo, con su título legible
        o["secciones"] = [[_titulo_seccion(enc), txt] for enc, txt in f.secciones if txt]
        for k in ("autor", "anio", "año", "url"):
            if f.get(k):
                o[k] = str(f.get(k))
        return o

    out = {}
    for e in ejes:
        for fid in e["fichas"]:
            out[fid] = ficha_json(corpus.fichas[fid], e["id"])
    # fuentes citadas y fichas de otros atlas a las que se enlaza: van como «externas»
    refs = set()
    for f in fichas:
        refs.update(f.conectado)
        refs.update(f.enlaces_cuerpo)
        refs.update(val.limpiar_enlace(x) for x in val.as_list(f.get("fuentes")))
    fuentes, externas = {}, {}
    for r in sorted(refs):
        if r in out or r not in corpus.fichas:
            continue
        g = corpus.fichas[r]
        if str(g.get("tipo")) == "fuente" or r.startswith("FUENTE-"):
            fuentes[r] = ficha_json(g)
        else:
            j = ficha_json(g)
            externas[r] = {k: j[k] for k in ("id", "label", "short", "categoria", "atlas")}

    secciones = d.get("secciones")
    if not secciones:
        secciones = [{"id": e["id"], "label": e["label"], "descripcion": e["categoria"], "ejes": [e["id"]]} for e in ejes]
    conocidos = {e["id"] for e in ejes}
    for s in secciones:
        malos = [x for x in s.get("ejes", []) if x not in conocidos]
        if malos:
            raise ErrorMotor(f"atlas {atlas_id}: la sección {s.get('id')} cita ejes que no existen: {malos}")

    # láminas: figuras opcionales (de momento tipo «ciclo»: fichas en círculo, con centro opcional)
    laminas = []
    for l in d.get("laminas") or []:
        nodos = [str(x) for x in l.get("nodos") or []]
        cen = l.get("centro")
        malos = [x for x in nodos + ([cen] if cen else []) if x not in out]
        if malos:
            raise ErrorMotor(f"atlas {atlas_id}: la lámina {l.get('id')} cita fichas que no están en el atlas: {malos}")
        laminas.append({"id": str(l["id"]), "label": str(l.get("label") or l["id"]), "tipo": str(l.get("tipo") or "ciclo"),
                        "descripcion": _f(l.get("descripcion")), "nota": _f(l.get("nota")),
                        "nodos": nodos, "centro": _f(cen)})

    return {
        "formato": "atlas-app/1",
        "atlas": {
            "id": atlas_id, "nombre": str(d.get("nombre") or atlas_id), "titulo": _f(d.get("titulo")),
            "descripcion": _f(d.get("descripcion")), "hub": _f(d.get("hub")),
            "intro": _f(d.get("intro")), "paleta": d.get("paleta") or {},
        },
        "secciones": secciones,
        "laminas": laminas,
        "ejes": ejes,
        "fichas": out,
        "fuentes": fuentes,
        "externas": externas,
        "titulos": {a: str(corpus.atlas[a].datos.get("nombre") or a) for a in sorted(corpus.atlas)},
    }


def _index_html(datos: dict) -> str:
    a = datos["atlas"]
    esc = lambda s: (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
    pal = "".join(f"{k}:{v};" for k, v in (a.get("paleta") or {}).items() if re.fullmatch(r"--[a-z0-9-]+", str(k)) and re.fullmatch(r"[#a-zA-Z0-9(),.% -]+", str(v)))
    h = (PLANTILLA / "index.html").read_text(encoding="utf-8")
    h = h.replace("{{TITULO}}", esc(a["nombre"] + (" — " + a["titulo"] if a.get("titulo") else "")))
    h = h.replace("{{NOMBRE}}", esc(a["nombre"])).replace("{{DESCRIPCION}}", esc(a.get("descripcion") or ""))
    h = h.replace("{{PALETA}}", '<link rel="stylesheet" href="content/paleta.css">' if pal else "")
    # los datos van también incrustados: así el atlas abre con doble clic, sin servidor
    h = h.replace("{{DATOS}}", f"<script>window.ATLAS_DATA = {_json_en_script(datos)};</script>")
    if "{{" in h:
        raise ErrorMotor("atlas-app: quedan marcadores {{…}} sin sustituir en index.html")
    return h


def _paleta_css(datos: dict) -> str:
    pal = "".join(f"{k}:{v};" for k, v in (datos["atlas"].get("paleta") or {}).items()
                  if re.fullmatch(r"--[a-z0-9-]+", str(k)) and re.fullmatch(r"[#a-zA-Z0-9(),.% -]+", str(v)))
    return f":root{{{pal}}}\n" if pal else ""


def construir_app(contenido, salida, solo=None, verbose=True) -> list[Path]:
    contenido, salida = Path(contenido).resolve(), Path(salida).resolve()
    val = cargar_validador(contenido)
    corpus = val.cargar(contenido)
    if corpus.errores:
        raise ErrorMotor(f"{len(corpus.errores)} errores de validación: no construyo nada")
    hechos = []
    for aid in sorted(corpus.atlas):
        if solo and aid not in solo:
            continue
        if not corpus.fichas_de(aid):
            continue
        datos = datos_app(corpus, val, aid)
        d = salida / aid
        (d / "app").mkdir(parents=True, exist_ok=True)
        (d / "content").mkdir(parents=True, exist_ok=True)
        for nombre in ("app.js", "styles.css"):
            shutil.copyfile(PLANTILLA / nombre, d / "app" / nombre)
        shutil.copyfile(D3, d / "app" / "d3.min.js")  # el grafo funciona sin internet
        (d / "content" / "atlas.json").write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        (d / "index.html").write_text(_index_html(datos), encoding="utf-8")
        if _paleta_css(datos):
            (d / "content" / "paleta.css").write_text(_paleta_css(datos), encoding="utf-8")
        if verbose:
            print(f"atlas-app {aid}: {len(datos['fichas'])} fichas, {len(datos['fuentes'])} fuentes → {d}")
        hechos.append(d)
    return hechos
