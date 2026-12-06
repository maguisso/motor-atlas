# Reglas para agentes

- Este repo es solo código. El contenido vive en `ecosistema-conocimiento`; nunca copies fichas aquí salvo en `tests/fixtures`.
- La plantilla `motor_atlas/plantilla/grafo-navegable.html` es la plantilla maestra de Luis. No la reescribas: los cambios de comportamiento van en `parche-ecosistema.js` siempre que sea posible.
- Antes de terminar: `python3 -m unittest -v` en verde.
- Si cambias el contrato (campos de ficha, `ecosistema.yaml`), sube `schema_version` en el repo de contenido y añade la versión a `SCHEMA_SOPORTADAS` aquí.
