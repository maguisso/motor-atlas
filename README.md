# motor-atlas

Convierte las fichas de [`ecosistema-conocimiento`](https://github.com/maguisso/ecosistema-conocimiento) en un grafo navegable por atlas. No guarda contenido: solo código.

```bash
pip install pyyaml
python3 -m motor_atlas construir --contenido ../ecosistema-conocimiento --salida dist                  # web de varias páginas
python3 -m motor_atlas construir --contenido ../ecosistema-conocimiento --salida dist --formato grafo  # grafo D3 clásico
python3 -m motor_atlas construir --contenido ../ecosistema-conocimiento --salida dist --formato ambos  # los dos
python3 -m motor_atlas construir --contenido ../ecosistema-conocimiento --atlas poiesis               # uno solo
python3 -m motor_atlas validar   --contenido ../ecosistema-conocimiento
```

Sale:

```
dist/
  index.html                 portal: todos los atlas + matriz de fichas puente
  ecosistema.json            todas las fichas con sus metadatos (para scripts e IA)
  <atlas>/index.html         formato atlas-app: portada, secciones, ejes, fichas, fuentes, cruces, láminas y grafo
  <atlas>/app/               plantilla común (app.js, styles.css, d3.min.js), idéntica en todos los atlas
  <atlas>/content/           atlas.json y paleta.css: lo único que cambia de un atlas a otro
  grafo/<atlas>/index.html   formato grafo (con --formato grafo o ambos): un solo HTML autocontenido
```

Los dos formatos funcionan sin internet y abriendo el archivo con doble clic: los datos van incrustados en el HTML y D3 viaja con la web.

## Formato atlas-app

Web de varias páginas al estilo del Atlas del poder. La plantilla (`motor_atlas/plantilla/atlas-app/`) no sabe nada de ningún atlas: todo sale de `content/atlas.json`, que se construye con las fichas y con `atlas/<id>.yaml`. Las claves `intro`, `paleta`, `secciones` y `laminas` del yaml están documentadas en el README del repo de contenido. Las fichas de otro atlas enlazan a su página en ese atlas (`../<atlas>/#f-ID`).

## Cómo funciona el formato grafo

1. **Importa el contrato del contenido.** Lee `schema/validar.py` del repo de contenido y comprueba su `schema_version`. Si hay errores de validación, no construye nada.
2. **Monta el objeto `FULL`** de cada atlas con el esquema exacto de `grafo-navegable-d3`: un nodo por eje de `atlas/<id>.yaml`, un nodo por ficha del atlas, un eje automático «Fuentes» y los `conectado` que caen dentro del atlas.
3. **Usa la plantilla maestra sin tocarla** (`motor_atlas/plantilla/grafo-navegable.html`, copia de `ARTEFACTOS HTML/_TEMPLATE-Grafo-Navegable.html`). Solo sustituye `{{PROJECT}}`, `{{HUB_LABEL}}` y el `FULL` vacío, incrusta D3 7.9.0 y añade al final `parche-ecosistema.js`.
4. **El parche solo añade:** sección «En otros atlas» y «También en» en el panel, `[[wikilinks]]` que saltan al atlas donde vive la ficha, y enlaces profundos (`poiesis/#MITO-Ariadna` abre esa ficha).
5. **Verifica antes de escribir** (paso 4 del skill): `node --check` del script y que el clic en un eje llama a `openPanel(d)`.

## Cambiar el visor

Para mejorar el grafo de todos los atlas a la vez, edita `motor_atlas/plantilla/grafo-navegable.html` y copia el cambio también a la plantilla maestra del vault para que no diverjan. Las sustituciones fallan con un error claro si la plantilla cambia de forma incompatible.

Paleta por atlas, sin tocar CSS: en `atlas/<id>.yaml` del contenido,

```yaml
paleta:
  --bg: "#f6f1e7"
  --accent: "#8a3b5c"
```

## Pruebas

```bash
python3 -m unittest -v
```

`tests/fixtures/contenido` es un ecosistema mínimo con dos atlas, una ficha puente, un enlace entre atlas y una fuente.
