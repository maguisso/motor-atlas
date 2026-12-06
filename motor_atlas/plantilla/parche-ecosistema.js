// ============================================================
// Parche del ecosistema (lo añade motor-atlas al final del script).
// Solo AÑADE comportamiento; no cambia nada de la plantilla maestra:
//  1. Enlaces a fichas de otros atlas: «En otros atlas» en el panel y
//     [[wikilinks]] que saltan al atlas donde vive esa ficha.
//  2. Fichas puente: «También en el atlas …».
//  3. Enlaces profundos: atlas/#ID abre esa ficha; al abrir una ficha
//     la URL cambia, así se puede compartir o guardar.
// ============================================================
(function () {
  if (typeof ECOSISTEMA === 'undefined') return;
  const E = ECOSISTEMA;

  function urlExterna(id) {
    const x = E.externos[id];
    if (!x || !x.atlas) return null;
    return '../' + encodeURIComponent(x.atlas) + '/index.html#' + encodeURIComponent(id);
  }

  function enlace(texto, href, titulo) {
    const a = document.createElement('a');
    a.textContent = texto;
    if (titulo) a.title = titulo;
    if (href) {
      a.href = href;
      a.onclick = (e) => { e.stopPropagation(); };
    } else {
      a.style.opacity = '0.6';
      a.style.cursor = 'default';
    }
    return a;
  }

  function cabecera(texto) {
    const h = document.createElement('div');
    h.className = 'links-heading';
    h.style.marginTop = '18px';
    h.textContent = texto;
    return h;
  }

  const openPanelOriginal = openPanel;
  openPanel = function (d, opts) {
    openPanelOriginal(d, opts);
    const linksEl = document.getElementById('panel-links');
    const fuera = (E.externosDe[d.id] || []);
    if (fuera.length) {
      linksEl.appendChild(cabecera('En otros atlas'));
      fuera.forEach(id => {
        const x = E.externos[id];
        const nombre = x && x.atlas ? (E.titulos[x.atlas] || x.atlas) : 'sin atlas';
        linksEl.appendChild(enlace('↗ ' + (x ? x.label : id) + ' · ' + nombre, urlExterna(id), id));
      });
    }
    const otros = E.otrosAtlas[d.id] || [];
    if (otros.length) {
      linksEl.appendChild(cabecera('También en'));
      otros.forEach(a => {
        linksEl.appendChild(enlace('◇ ' + (E.titulos[a] || a), '../' + encodeURIComponent(a) + '/index.html#' + encodeURIComponent(d.id)));
      });
    }
    if (d.id && d.type !== 'hub') {
      try { history.replaceState(null, '', '#' + encodeURIComponent(d.id)); } catch (e) {}
    }
  };

  // [[wikilink]] a una ficha que no está en este atlas: ir al atlas donde vive
  document.getElementById('panel').addEventListener('click', (e) => {
    const link = e.target.closest('.wikilink');
    if (!link || allNodeById.get(link.dataset.target)) return;
    const url = urlExterna(link.dataset.target);
    if (url) window.location.href = url;
  });

  function abrirDesdeHash() {
    const id = decodeURIComponent((location.hash || '').slice(1));
    if (!id) return;
    const n = allNodeById.get(id);
    if (n) setTimeout(() => jumpToNode(n), 600);
  }
  window.addEventListener('hashchange', abrirDesdeHash);
  abrirDesdeHash();
})();
