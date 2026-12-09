#!/usr/bin/env python3
"""Validador y lector del ecosistema de conocimiento.

Es el contrato ejecutable del repo: define qué es una ficha válida.
Lo usan tres clientes:
  - tú, en local:          python3 schema/validar.py
  - GitHub Actions:        en cada push y cada pull request
  - motor-atlas:           import validar; corpus = validar.cargar(raiz)

Solo depende de la biblioteca estándar y de PyYAML (pip install pyyaml).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("Falta PyYAML: pip install pyyaml")

SCHEMA_VERSION = 1

# Caracteres que Obsidian no admite en nombres de nota (y que rompen URLs).
ID_PROHIBIDOS = re.compile(r'[\\/:*?"<>|#^\[\]]')
WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
CONECTADO_LINEA = re.compile(r"^\s*\*?\s*Conectado con\s*:(.*)$", re.IGNORECASE | re.MULTILINE)
SHORT_MAX = 32
PALABRAS_MIN = 400
LABEL_LARGO = 25

OBLIGATORIOS_CONCEPTO = ["id", "label", "short", "tipo", "categoria", "atlas", "ejes", "estado"]
OBLIGATORIOS_FUENTE = ["id", "label", "short", "tipo", "estado"]


def normalizar(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s).strip().upper()


@dataclass
class Ficha:
    id: str
    ruta: Path
    meta: dict
    titulo_h1: str | None
    secciones: list[tuple[str, str]]          # (encabezado original, texto)
    enlaces_cuerpo: list[str]                 # wikilinks del cuerpo, en orden
    conectado: list[str] = field(default_factory=list)  # frontmatter + línea "Conectado con"

    @property
    def prefijo(self) -> str:
        return self.id.split("-", 1)[0] if "-" in self.id else ""

    def get(self, k, default=None):
        return self.meta.get(k, default)


@dataclass
class Atlas:
    id: str
    ruta: Path
    datos: dict

    @property
    def ejes(self) -> list[dict]:
        return self.datos.get("ejes") or []


@dataclass
class Corpus:
    raiz: Path
    config: dict
    fichas: dict[str, Ficha]
    atlas: dict[str, Atlas]
    errores: list[str]
    avisos: list[str]

    def fichas_de(self, atlas_id: str) -> list[Ficha]:
        return sorted(
            (f for f in self.fichas.values() if atlas_id in as_list(f.get("atlas"))),
            key=lambda f: f.id,
        )

    def eje_de(self, ficha: Ficha, atlas_id: str) -> str | None:
        for e in as_list(ficha.get("ejes")):
            a, _, eje = str(e).partition("/")
            if a == atlas_id:
                return eje
        return None


def as_list(v) -> list:
    if v is None:
        return []
    if isinstance(v, list):
        return [x for x in v if x is not None]
    return [v]


def limpiar_enlace(v: str) -> str:
    """Acepta 'ID' o '[[ID]]' o '[[ID|alias]]' en listas del frontmatter."""
    v = str(v).strip()
    m = WIKILINK.fullmatch(v)
    return m.group(1).strip() if m else v


def partir_frontmatter(texto: str) -> tuple[dict | None, str, str | None]:
    if not texto.startswith("---"):
        return None, texto, "no empieza con frontmatter YAML (---)"
    partes = re.split(r"^---\s*$", texto, maxsplit=2, flags=re.MULTILINE)
    if len(partes) < 3:
        return None, texto, "frontmatter sin cerrar (falta el segundo ---)"
    try:
        meta = yaml.safe_load(partes[1]) or {}
    except yaml.YAMLError as e:
        return None, partes[2], f"YAML inválido: {e}"
    if not isinstance(meta, dict):
        return None, partes[2], "el frontmatter no es un diccionario"
    return meta, partes[2], None


def leer_cuerpo(cuerpo: str):
    titulo = None
    m = re.search(r"^#\s+(.+)$", cuerpo, re.MULTILINE)
    if m:
        titulo = m.group(1).strip()

    conectado = []
    for linea in CONECTADO_LINEA.findall(cuerpo):
        conectado += [x.strip() for x in WIKILINK.findall(linea)]
    cuerpo_sin_conectado = CONECTADO_LINEA.sub("", cuerpo)

    secciones = []
    trozos = re.split(r"^#{2,3}\s+(.+?)\s*$", cuerpo_sin_conectado, flags=re.MULTILINE)
    # trozos = [preambulo, enc1, txt1, enc2, txt2, ...]
    for i in range(1, len(trozos), 2):
        secciones.append((trozos[i].strip(), trozos[i + 1].strip()))

    enlaces = [x.strip() for x in WIKILINK.findall(cuerpo_sin_conectado)]
    return titulo, secciones, enlaces, conectado


def leer_ficha(ruta: Path, errores: list[str]) -> Ficha | None:
    texto = ruta.read_text(encoding="utf-8")
    meta, cuerpo, err = partir_frontmatter(texto)
    if err:
        errores.append(f"{ruta}: {err}")
        return None
    titulo, secciones, enlaces, conectado_linea = leer_cuerpo(cuerpo)
    meta.setdefault("id", ruta.stem)
    if not meta.get("label") and titulo:
        meta["label"] = titulo  # compatibilidad con fichas antiguas del vault
    conectado = [limpiar_enlace(x) for x in as_list(meta.get("conectado"))]
    for c in conectado_linea:
        if c not in conectado:
            conectado.append(c)
    return Ficha(str(meta["id"]), ruta, meta, titulo, secciones, enlaces, conectado)


def cargar(raiz: Path | str) -> Corpus:
    raiz = Path(raiz).resolve()
    errores: list[str] = []
    avisos: list[str] = []
    config = yaml.safe_load((raiz / "ecosistema.yaml").read_text(encoding="utf-8")) or {}
    if config.get("schema_version") != SCHEMA_VERSION:
        errores.append(
            f"ecosistema.yaml: schema_version {config.get('schema_version')} "
            f"no coincide con el validador ({SCHEMA_VERSION})"
        )
    prefijos: dict = config.get("prefijos") or {}

    # ---- atlas
    atlas: dict[str, Atlas] = {}
    for ruta in sorted((raiz / "atlas").glob("*.yaml")):
        datos = yaml.safe_load(ruta.read_text(encoding="utf-8")) or {}
        aid = datos.get("id")
        if not aid:
            errores.append(f"{ruta}: falta 'id'")
            continue
        if aid != ruta.stem:
            errores.append(f"{ruta}: id '{aid}' no coincide con el nombre del archivo")
        if aid in atlas:
            errores.append(f"{ruta}: atlas duplicado '{aid}'")
        for k in ("nombre", "hub"):
            if not datos.get(k):
                errores.append(f"{ruta}: falta '{k}'")
        vistos = set()
        for eje in datos.get("ejes") or []:
            if not isinstance(eje, dict) or not eje.get("id") or not eje.get("label"):
                errores.append(f"{ruta}: cada eje necesita 'id' y 'label' ({eje!r})")
                continue
            if eje["id"] in vistos:
                errores.append(f"{ruta}: eje duplicado '{eje['id']}'")
            vistos.add(eje["id"])
        _validar_presentacion(ruta, datos, vistos, errores)
        atlas[aid] = Atlas(aid, ruta, datos)

    # ---- fichas y fuentes
    fichas: dict[str, Ficha] = {}
    for pref, p in prefijos.items():
        carpeta = raiz / p["carpeta"]
        if not carpeta.is_dir():
            avisos.append(f"ecosistema.yaml: la carpeta {p['carpeta']} del prefijo {pref} no existe")
            continue
        for ruta in sorted(carpeta.rglob("*.md")):
            if ruta.name.startswith("_") or ruta.name.lower() == "readme.md":
                continue
            f = leer_ficha(ruta, errores)
            if not f:
                continue
            rel = ruta.relative_to(raiz)
            if f.id != ruta.stem:
                errores.append(f"{rel}: id '{f.id}' ≠ nombre de archivo '{ruta.stem}' (Obsidian enlaza por nombre)")
            if ID_PROHIBIDOS.search(f.id) or f.id != f.id.strip():
                errores.append(f"{rel}: id '{f.id}' contiene caracteres no válidos para Obsidian/URL")
            if f.prefijo != pref:
                errores.append(f"{rel}: id '{f.id}' debería empezar por '{pref}-' (está en {p['carpeta']})")
            if f.id in fichas:
                errores.append(f"{rel}: id duplicado '{f.id}' (también en {fichas[f.id].ruta.relative_to(raiz)})")
                continue
            fichas[f.id] = f

    corpus = Corpus(raiz, config, fichas, atlas, errores, avisos)
    _validar_fichas(corpus)
    _validar_laminas(corpus)
    return corpus


PALETA_CLAVE = re.compile(r"--[a-z0-9-]+")
PALETA_VALOR = re.compile(r"[#a-zA-Z0-9(),.% -]+")


def _validar_presentacion(ruta: Path, datos: dict, ejes: set, errores: list[str]) -> None:
    """Claves opcionales de presentación del atlas: intro, paleta, secciones, laminas."""
    for k, v in (datos.get("paleta") or {}).items():
        if not PALETA_CLAVE.fullmatch(str(k)) or not PALETA_VALOR.fullmatch(str(v)):
            errores.append(f"{ruta}: paleta '{k}: {v}' no válida (clave --nombre, valor de color CSS)")
    usados: dict[str, str] = {}
    ids = set()
    for s in datos.get("secciones") or []:
        if not isinstance(s, dict) or not s.get("id") or not s.get("label") or not s.get("ejes"):
            errores.append(f"{ruta}: cada sección necesita 'id', 'label' y 'ejes' ({s!r})")
            continue
        if s["id"] in ids:
            errores.append(f"{ruta}: sección duplicada '{s['id']}'")
        ids.add(s["id"])
        for e in s["ejes"]:
            if e not in ejes:
                errores.append(f"{ruta}: la sección '{s['id']}' cita el eje inexistente '{e}'")
            elif e in usados:
                errores.append(f"{ruta}: el eje '{e}' está en dos secciones ('{usados[e]}' y '{s['id']}')")
            usados[e] = s["id"]
    if datos.get("secciones"):
        for e in sorted(ejes - set(usados)):
            errores.append(f"{ruta}: el eje '{e}' no está en ninguna sección")
    for l in datos.get("laminas") or []:
        if not isinstance(l, dict) or not l.get("id") or not l.get("nodos"):
            errores.append(f"{ruta}: cada lámina necesita 'id' y 'nodos' ({l!r})")
        elif (l.get("tipo") or "ciclo") != "ciclo":
            errores.append(f"{ruta}: lámina '{l['id']}': tipo '{l.get('tipo')}' no soportado (solo 'ciclo')")


def _validar_laminas(c: "Corpus") -> None:
    for at in c.atlas.values():
        ids = {f.id for f in c.fichas_de(at.id)}
        for l in at.datos.get("laminas") or []:
            if not isinstance(l, dict):
                continue
            for x in list(l.get("nodos") or []) + ([l["centro"]] if l.get("centro") else []):
                if x not in ids:
                    c.errores.append(f"atlas/{at.id}.yaml: la lámina '{l.get('id')}' cita '{x}', que no es una ficha de este atlas")


def _validar_fichas(c: Corpus) -> None:
    tipos = set(c.config.get("tipos") or [])
    estados = set(c.config.get("estados") or [])
    prefijos = set((c.config.get("prefijos") or {}).keys())
    ejes_por_atlas = {a: {e["id"] for e in at.ejes if isinstance(e, dict) and e.get("id")} for a, at in c.atlas.items()}
    citados: dict[str, int] = {}

    for f in c.fichas.values():
        rel = f.ruta.relative_to(c.raiz)
        es_fuente = f.get("tipo") == "fuente"
        for k in OBLIGATORIOS_FUENTE if es_fuente else OBLIGATORIOS_CONCEPTO:
            if f.get(k) in (None, "", []):
                c.errores.append(f"{rel}: falta el campo obligatorio '{k}'")
        if f.get("tipo") and f.get("tipo") not in tipos:
            c.errores.append(f"{rel}: tipo '{f.get('tipo')}' no está en {sorted(tipos)}")
        if f.get("estado") and f.get("estado") not in estados:
            c.errores.append(f"{rel}: estado '{f.get('estado')}' no está en {sorted(estados)}")
        if es_fuente and f.prefijo != "FUENTE":
            c.errores.append(f"{rel}: tipo 'fuente' solo para ids FUENTE-")
        if f.prefijo == "FUENTE" and not es_fuente:
            c.errores.append(f"{rel}: las fichas FUENTE- deben llevar tipo: fuente")

        label, short = str(f.get("label") or ""), str(f.get("short") or "")
        if short and len(short) > SHORT_MAX:
            c.errores.append(f"{rel}: 'short' tiene {len(short)} caracteres (máx. {SHORT_MAX}); es la etiqueta del nodo")
        if short and len(label) > LABEL_LARGO and short == label:
            c.errores.append(f"{rel}: 'short' no puede ser igual a un 'label' largo")

        # atlas y ejes
        atlas_f = [str(a) for a in as_list(f.get("atlas"))]
        ejes_f = [str(e) for e in as_list(f.get("ejes"))]
        for a in atlas_f:
            if a not in c.atlas:
                c.errores.append(f"{rel}: atlas '{a}' no existe en atlas/")
        cuenta: dict[str, int] = {}
        for e in ejes_f:
            a, sep, eje = e.partition("/")
            if not sep:
                c.errores.append(f"{rel}: eje '{e}' debe escribirse 'atlas/eje' (p. ej. crea/umbrales)")
                continue
            cuenta[a] = cuenta.get(a, 0) + 1
            if a not in atlas_f:
                c.errores.append(f"{rel}: eje '{e}' pertenece a un atlas que no está en 'atlas'")
            elif a in ejes_por_atlas and eje not in ejes_por_atlas[a]:
                c.errores.append(f"{rel}: el eje '{eje}' no está definido en atlas/{a}.yaml")
        for a in atlas_f:
            if a in c.atlas and cuenta.get(a, 0) != 1:
                c.errores.append(f"{rel}: necesita exactamente un eje para el atlas '{a}' (tiene {cuenta.get(a, 0)})")

        # enlaces
        for destino in f.conectado:
            citados[destino] = citados.get(destino, 0) + 1
            if destino == f.id:
                c.avisos.append(f"{rel}: se enlaza a sí misma en 'conectado'")
            elif destino not in c.fichas:
                c.errores.append(f"{rel}: enlace roto en 'conectado' → {destino}")
        for destino in f.enlaces_cuerpo:
            if destino in c.fichas:
                citados[destino] = citados.get(destino, 0) + 1
                continue
            pref = destino.split("-", 1)[0]
            if pref in prefijos:
                c.errores.append(f"{rel}: enlace roto en el texto → [[{destino}]]")
            else:
                c.avisos.append(f"{rel}: [[{destino}]] apunta fuera del ecosistema (nota del vault)")
        for fu in as_list(f.get("fuentes")):
            fu = limpiar_enlace(fu)
            if fu not in c.fichas:
                c.errores.append(f"{rel}: fuente inexistente → {fu}")
            elif c.fichas[fu].get("tipo") != "fuente":
                c.errores.append(f"{rel}: '{fu}' está en 'fuentes' pero no es tipo fuente")

        # densidad: una ficha concepto es un texto de estudio, no una etiqueta
        if f.get("tipo") in ("concepto", "puente") and f.get("estado") != "obsoleto":
            palabras = sum(len(t.split()) for _, t in f.secciones)
            if palabras < PALABRAS_MIN:
                c.avisos.append(f"{rel}: solo {palabras} palabras (mínimo recomendado {PALABRAS_MIN})")

        # ciclo de vida
        if f.get("estado") == "obsoleto":
            r = f.get("reemplazado_por")
            if r and limpiar_enlace(r) not in c.fichas:
                c.errores.append(f"{rel}: reemplazado_por → {r} no existe")

    for f in c.fichas.values():
        if f.get("estado") == "obsoleto":
            continue
        for d in f.conectado:
            if d in c.fichas and c.fichas[d].get("estado") == "obsoleto":
                c.avisos.append(f"{f.ruta.relative_to(c.raiz)}: enlaza a la ficha obsoleta {d}")

    for at in c.atlas.values():
        usados = {c.eje_de(f, at.id) for f in c.fichas_de(at.id)}
        for e in at.ejes:
            if isinstance(e, dict) and e.get("id") and e["id"] not in usados:
                c.avisos.append(f"atlas/{at.id}.yaml: el eje '{e['id']}' no tiene fichas todavía")


def informe(c: Corpus) -> dict:
    puentes = [f.id for f in c.fichas.values() if len(as_list(f.get("atlas"))) > 1]
    return {
        "fichas": len([f for f in c.fichas.values() if f.get("tipo") != "fuente"]),
        "fuentes": len([f for f in c.fichas.values() if f.get("tipo") == "fuente"]),
        "atlas": {a: len(c.fichas_de(a)) for a in sorted(c.atlas)},
        "puentes": sorted(puentes),
        "errores": c.errores,
        "avisos": c.avisos,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Valida las fichas del ecosistema.")
    ap.add_argument("raiz", nargs="?", default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--json", action="store_true", help="salida en JSON")
    ap.add_argument("--estricto", action="store_true", help="los avisos también fallan")
    args = ap.parse_args(argv)
    c = cargar(args.raiz)
    inf = informe(c)
    if args.json:
        print(json.dumps(inf, ensure_ascii=False, indent=2))
    else:
        print(f"{inf['fichas']} fichas · {inf['fuentes']} fuentes · {len(inf['puentes'])} puentes")
        for a, n in inf["atlas"].items():
            print(f"  atlas {a}: {n} fichas")
        for e in c.errores:
            print(f"ERROR  {e}")
        for w in c.avisos:
            print(f"aviso  {w}")
        print("OK" if not c.errores else f"{len(c.errores)} errores")
    falla = bool(c.errores) or (args.estricto and bool(c.avisos))
    return 1 if falla else 0


if __name__ == "__main__":
    sys.exit(main())
