/* Plantilla «atlas-app» de motor-atlas: lee content/atlas.json y monta el atlas.
   Común a todos los atlas. Nada de aquí sabe de un atlas concreto. */
{
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const esc=v=>String(v??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const norm=s=>String(s??"").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g,"");
let D=null,VIEWS={},sel={},BACK={},EJE={},SEC_OF={},NUM={};

/* Prefijos del ecosistema: color y nombre. Uno desconocido recibe un color libre. */
const PREF={CREA:["Creatividad","var(--por)"],MITO:["Mitos","var(--f5)"],ESTADO:["Estados","var(--acc)"],SIS:["Sistemas","var(--f3)"],PODER:["Poder","var(--f1)"],FUENTE:["Fuentes","var(--f6)"]};
const SPARE=["var(--f2)","var(--f4)","var(--f7)"];
const pfx=id=>String(id).split("-")[0];
const pinfo=id=>{const p=pfx(id);if(!PREF[p])PREF[p]=[p,SPARE[Object.keys(PREF).length%SPARE.length]];return PREF[p]};
const pcol=id=>pinfo(id)[1];

const F=id=>D.fichas[id]||D.fuentes[id]||null;
const X=id=>D.externas[id]||null;
const href=id=>D.fichas[id]?"#f-"+id:D.fuentes[id]?"#fuente-"+id:"#x-"+id;
const lab=id=>{const f=F(id)||X(id);return f?(f.short||f.label):id};
const chip=id=>{const f=F(id),x=X(id);if(!f&&!x)return `<span class="chip" title="No está en este atlas">${esc(id)}</span>`;
  return `<a class="chip" href="${href(id)}"><span class="dot" style="background:${pcol(id)}"></span>${esc(lab(id))}</a>`};
const ejeChip=e=>`<a class="chip" href="#eje-${e.id}"><span class="dot" style="background:var(--ink)"></span>${esc(e.label)}</a>`;

/* Markdown ligero: párrafos, ### subtítulos, > citas, listas, **negrita**, *cursiva*, "citas", [[ID]] y [[ID|texto]] */
function inl(t){
  let s=esc(t);
  s=s.replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g,(m,id,tx)=>{id=id.trim();const ok=F(id)||X(id);return ok?`<a class="wl${D.fichas[id]||D.fuentes[id]?"":" ext"}" href="${href(id)}">${esc(tx||lab(id))}</a>`:esc(tx||id)});
  s=s.replace(/\*\*(.+?)\*\*/g,"<strong>$1</strong>").replace(/(^|[^*\w])\*([^*\n]+)\*(?!\w)/g,"$1<em>$2</em>");
  s=s.replace(/&quot;([^&]{2,}?)&quot;/g,"“<em class=\"cita\">$1</em>”");
  return s}
function md(t){if(!t)return "";const out=[];let buf=[],list=null,lt="ul",quote=[];
  const flush=()=>{if(buf.length){out.push(`<p>${inl(buf.join(" "))}</p>`);buf=[]}if(list){out.push(`<${lt}>${list.map(x=>`<li>${inl(x)}</li>`).join("")}</${lt}>`);list=null}if(quote.length){out.push(`<blockquote><p>${inl(quote.join(" "))}</p></blockquote>`);quote=[]}};
  String(t).split(/\n/).forEach(l=>{const L=l.trim();
    if(!L){flush();return}
    if(/^\*?Conectado con:/i.test(L))return;
    let m;
    if(m=L.match(/^#{2,4}\s+(.*)/)){flush();out.push(`<h4>${inl(m[1])}</h4>`);return}
    if(m=L.match(/^>\s?(.*)/)){if(buf.length||list)flush();quote.push(m[1]);return}
    if(m=L.match(/^[-*•]\s+(.*)/)){if(buf.length||quote.length||(list&&lt!=="ul"))flush();lt="ul";(list=list||[]).push(m[1]);return}
    if(m=L.match(/^\d{1,2}[.)]\s+(.*)/)){if(buf.length||quote.length||(list&&lt!=="ol"))flush();lt="ol";(list=list||[]).push(m[1]);return}
    if(quote.length||list)flush();buf.push(L)});
  flush();return out.join("")}
const txt=t=>String(t??"").replace(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/g,(m,a,b)=>b||a).replace(/[*_#>]/g,"");

const tip=()=>$("#tip");
function showTip(e,t){const T=tip();T.textContent=t;T.style.display="block";T.style.left=Math.min(innerWidth-290,e.clientX+12)+"px";T.style.top=(e.clientY+12)+"px"}
function hideTip(){const T=tip();if(T)T.style.display="none"}
function fig(id,draw){const s=document.getElementById(id);if(!s)return;let w=0,h=0;const ro=new ResizeObserver(()=>{if(!document.body.contains(s)){ro.disconnect();return}if(s.clientWidth>60&&s.clientHeight>60&&(s.clientWidth!==w||s.clientHeight!==h)){w=s.clientWidth;h=s.clientHeight;draw(s,w,h)}});ro.observe(s)}
const SVGNS="http://www.w3.org/2000/svg";

/* ---------- índices ---------- */
function index(){
  const ord=[];D.secciones.forEach(s=>(s.ejes||[]).forEach(x=>{if(!ord.includes(x))ord.push(x)}));
  D.ejes.sort((a,b)=>{const i=ord.indexOf(a.id),j=ord.indexOf(b.id);return (i<0?999:i)-(j<0?999:j)});
  D.ejes.forEach((e,i)=>{EJE[e.id]=e;e.n=i+1});
  D.secciones.forEach((s,i)=>{s.n=i+1;(s.ejes||[]).forEach(x=>SEC_OF[x]=s)});
  Object.values(D.fichas).forEach(f=>{(f.conectado||[]).forEach(t=>{(BACK[t]=BACK[t]||new Set()).add(f.id)});(f.fuentes||[]).forEach(t=>{(BACK[t]=BACK[t]||new Set()).add(f.id)})});
  D.ejes.forEach(e=>e.fichas.forEach((id,k)=>NUM[id]=k+1));
}
const back=id=>[...(BACK[id]||[])].filter(x=>D.fichas[x]);

/* ---------- navegación ---------- */
const ATLAS_TAB={id:"_atlas",label:"Atlas entero",descripcion:"Todo el atlas a la vez: grafo, láminas, cruces entre ejes y fuentes."};
function atlasPills(){const P=[["grafo","Grafo"]];(D.laminas||[]).forEach(l=>P.push(["lam-"+l.id,l.label]));P.push(["cruces","Cruces entre ejes"],["fuentes","Fuentes"]);return P}
function nav(v,ejeId){
  const S=v==="inicio"?null:ejeId?SEC_OF[ejeId]:ATLAS_TAB;
  $("#tabs").innerHTML=`<a href="#inicio" ${!S?'aria-current="page"':""}>Inicio</a>`+D.secciones.map(s=>`<a href="#eje-${s.ejes[0]}" ${s===S?'aria-current="page"':""}><span class="gn">${s.n}</span>${esc(s.label)}</a>`).join("")+`<a href="#grafo" ${S===ATLAS_TAB?'aria-current="page"':""}><span class="gn">✦</span>${esc(ATLAS_TAB.label)}</a>`;
  if(!S){$("#subs").innerHTML="";return}
  if(S===ATLAS_TAB){$("#subs").innerHTML=`<div class="subin"><span class="mut small">${esc(S.descripcion)}</span><span class="pills">${atlasPills().map(([h,t])=>`<a href="#${h}" ${h===v?'aria-current="page"':""}>${esc(t)}</a>`).join("")}</span></div>`;return}
  $("#subs").innerHTML=`<div class="subin">${S.ejes.length>1?`<span class="stages">${S.ejes.map(x=>`<a href="#eje-${x}" ${x===ejeId?'aria-current="page"':""}>${esc(EJE[x].label)}</a>`).join("")}</span>`:""}<span class="mut small">${esc(S.descripcion||"")}</span></div>`}

/* ---------- inicio ---------- */
VIEWS.inicio=()=>{const a=D.atlas,nf=Object.keys(D.fichas).length,nx=Object.keys(D.externas).length;
  const lam=(D.laminas||[])[0];
  const counts={};Object.keys(D.fichas).forEach(id=>{const p=pinfo(id)[0];counts[p]=(counts[p]||0)+1});
  const max=Math.max(...D.ejes.map(e=>e.fichas.length));
  $("#main").innerHTML=`<h2>${esc(a.titulo||"Cómo usar este atlas")}</h2>
  ${a.intro?md(a.intro):`<p class="lead">${esc(a.descripcion||"")}</p>`}
  <p class="stat"><span><b>${nf}</b>fichas</span><span><b>${D.ejes.length}</b>ejes</span><span><b>${Object.keys(D.fuentes).length}</b>fuentes</span>${nx?`<span><b>${nx}</b>enlaces a otros atlas</span>`:""}</p>
  <p class="key">${Object.entries(counts).map(([p,n])=>`<span><span class="dot" style="background:${Object.values(PREF).find(x=>x[0]===p)?.[1]||"var(--f2)"}"></span>${esc(p)} · ${n}</span>`).join("")}</p>
  <p><a class="btn" href="#eje-${D.secciones[0].ejes[0]}">Empezar por ${esc(EJE[D.secciones[0].ejes[0]].label)}</a> <a class="btn ghost" href="#grafo">Ver el grafo</a>${lam?` <a class="btn ghost" href="#lam-${lam.id}">${esc(lam.label)}</a>`:""} <a class="btn ghost" href="#cruces">Cruces entre ejes</a></p>
  ${D.secciones.map(s=>`<section class="sec"><h3><span class="gn">${s.n}</span>${esc(s.label)}</h3>${s.descripcion?`<p class="mut">${esc(s.descripcion)}</p>`:""}<div class="tiles">${s.ejes.map(x=>{const e=EJE[x];return `<a class="tile card" href="#eje-${e.id}"><span class="mut small">${e.fichas.length} fichas</span><b>${esc(e.label)}</b><span>${esc(txt(e.categoria||""))}</span><span class="bar2"><b style="width:${Math.round(100*e.fichas.length/max)}%"></b></span></a>`}).join("")}</div></section>`).join("")}
  <section class="sec"><h3><span class="gn">✦</span>${esc(ATLAS_TAB.label)}</h3><p class="mut">${esc(ATLAS_TAB.descripcion)}</p><div class="tiles">${atlasPills().map(([h,t])=>`<a class="tile card" href="#${h}"><span class="mut small">Vista</span><b>${esc(t)}</b><span>${esc(h==="grafo"?"Todas las fichas y sus enlaces. Arrastra, acerca y pulsa un nodo.":h==="cruces"?"Qué ejes se tocan más entre sí, y por qué fichas.":h==="fuentes"?"Los libros y textos de los que sale cada ficha.":(D.laminas.find(l=>"lam-"+l.id===h)||{}).descripcion||"")}</span></a>`).join("")}</div></section>`};

/* ---------- eje: lista + ficha lateral ---------- */
VIEWS.eje=()=>{const e=EJE[sel.eje];const S=SEC_OF[e.id];
  const cross={};e.fichas.forEach(id=>(D.fichas[id].conectado||[]).forEach(t=>{const g=D.fichas[t];if(g&&g.eje!==e.id)cross[g.eje]=(cross[g.eje]||0)+1}));
  const cr=Object.entries(cross).sort((a,b)=>b[1]-a[1]).slice(0,6);
  $("#main").innerHTML=`<p class="mut small" style="margin:0">Eje ${e.n} de ${D.ejes.length} · ${esc(S.label)}</p><h2 style="font-size:clamp(24px,3vw,34px)">${esc(e.label)}</h2>
  <p class="lead">${inl(e.categoria||"")}</p>
  <div class="grid"><div>${md(e.que)}${md(e.contexto)}
  <h3>${e.fichas.length} fichas</h3><ul class="list" id="lst">${e.fichas.map((id,k)=>{const f=D.fichas[id];return `<li><a href="#f-${id}" data-id="${id}"><span class="num">${k+1}</span><span><span class="pref" style="background:${pcol(id)}">${esc(pinfo(id)[0])}</span><b>${esc(f.label)}</b><span class="mut">${inl(f.categoria)}</span></span></a></li>`}).join("")}</ul></div>
  <aside class="card side" id="sd"></aside></div>`;
  const side=id=>{const f=D.fichas[id];$$("#lst a").forEach(a=>a.setAttribute("aria-current",a.dataset.id===id));
    $("#sd").innerHTML=`<p class="mut small" style="margin:0"><span class="dot" style="background:${pcol(id)}"></span>${esc(pinfo(id)[0])} · ficha ${NUM[id]}</p><h3 style="margin-top:4px;font-size:22px">${esc(f.label)}</h3><p>${inl(f.categoria)}</p>${f.que?`<div class="small">${md(clip(f.que,420))}</div>`:""}<p><a class="btn" href="#f-${id}">Abrir ficha</a></p>${(f.conectado||[]).length?`<h4>Conectado con</h4><p>${f.conectado.map(chip).join("")}</p>`:""}${cr.length?`<h4>Este eje cruza con</h4><p>${cr.map(([x,n])=>`<a class="chip" href="#eje-${x}">${esc(EJE[x].label)} · ${n}</a>`).join("")}</p>`:""}`};
  $$("#lst a").forEach(a=>{a.addEventListener("mouseenter",()=>side(a.dataset.id));a.addEventListener("focus",()=>side(a.dataset.id))});
  if(e.fichas.length)side(e.fichas[0]);else $("#sd").innerHTML=`<p class="mut">Este eje todavía no tiene fichas.</p>`};
const clip=(t,n)=>{t=String(t);if(t.length<=n)return t;const c=t.slice(0,n);return c.slice(0,c.lastIndexOf(" "))+"…"};

/* ---------- artículo ---------- */
function article(o){const S=o.secs.filter(s=>s&&s[1]&&String(s[1]).replace(/<[^>]+>/g,"").trim());
  $("#main").innerHTML=`<nav class="crumbs small">${o.back?`<a href="${o.back[0]}">← ${esc(o.back[1])}</a>`:""}${o.prev?` · <a href="${o.prev[0]}">‹ ${esc(o.prev[1])}</a>`:""}${o.next?` · <a href="${o.next[0]}">${esc(o.next[1])} ›</a>`:""}</nav>
  <div class="art"><article><p class="mut small" style="margin:0">${o.kicker}</p><h2 style="font-size:clamp(26px,3.4vw,40px);margin:4px 0 8px">${esc(o.title)}</h2>${o.lead?`<p class="lead">${inl(o.lead)}</p>`:""}
  ${S.length>3?`<p class="toc small">${S.map((s,i)=>`<a href="javascript:void 0" data-sec="${i}">${esc(s[0])}</a>`).join(" · ")}</p>`:""}
  ${S.map((s,i)=>`<section id="sec${i}"><h3>${esc(s[0])}</h3>${s[1]}</section>`).join("")}</article>
  <aside class="rail"><div class="card">${o.rail}</div></aside></div>
  <nav class="crumbs small" style="margin-top:20px">${o.prev?`<a href="${o.prev[0]}">‹ ${esc(o.prev[1])}</a>`:""}${o.next?` · <a href="${o.next[0]}">${esc(o.next[1])} ›</a>`:""}</nav>`;
  $$("[data-sec]").forEach(a=>a.onclick=()=>document.getElementById("sec"+a.dataset.sec).scrollIntoView({behavior:"smooth"}))}
const railH=parts=>parts.filter(p=>p&&p[1]).map(p=>`<h4 style="margin:12px 0 4px">${esc(p[0])}</h4><p>${p[1]}</p>`).join("");
const grouped=ids=>{const G={};ids.forEach(id=>{const k=D.fichas[id]||D.fuentes[id]?pinfo(id)[0]:"Otros atlas";(G[k]=G[k]||[]).push(id)});return Object.entries(G).map(([k,v])=>[k,v.map(chip).join("")])};

/* secciones de la ficha: todas las del archivo si el motor las manda; si no, los cuatro bloques clásicos */
const secsDe=f=>(f.secciones&&f.secciones.length)?f.secciones.map(([t,x])=>[t,md(x)]):[["Qué",md(f.que)],["Contexto",md(f.contexto)],["Concepto tratado",md(f.concepto)],["Definición",md(f.definicion)]];
VIEWS.ficha=()=>{const f=D.fichas[sel.f],e=EJE[f.eje],L=e.fichas,k=L.indexOf(f.id);
  const pv=k>0?L[k-1]:null,nx=k<L.length-1?L[k+1]:null;
  const conn=f.conectado||[],citado=back(f.id).filter(x=>!conn.includes(x));
  const otros=(f.atlas||[]).filter(a=>a!==D.atlas.id).map(a=>`<span class="chip">${esc(D.titulos[a]||a)}</span>`).join("");
  article({back:["#eje-"+e.id,e.label],prev:pv&&["#f-"+pv,lab(pv)],next:nx&&["#f-"+nx,lab(nx)],
    kicker:`<span class="pref" style="background:${pcol(f.id)}">${esc(pinfo(f.id)[0])}</span>${esc(e.label)} · ficha ${k+1} de ${L.length}${f.estado&&f.estado!=="publicado"?` · <span title="Estado de la ficha en el repositorio">${esc(f.estado)}</span>`:""}`,
    title:f.label,lead:f.categoria,
    secs:secsDe(f),
    rail:railH([["Eje",ejeChip(e)],...grouped(conn).map(([g,h])=>["Conectado · "+g,h]),["Citado por",citado.map(chip).join("")],["Fuentes",(f.fuentes||[]).map(chip).join("")],["También en",otros]])})};

VIEWS.fuente=()=>{const f=D.fuentes[sel.fu],ids=Object.keys(D.fuentes).sort((a,b)=>lab(a).localeCompare(lab(b))),k=ids.indexOf(f.id);
  const cit=back(f.id);const by={};cit.forEach(id=>{const e=D.fichas[id].eje;(by[e]=by[e]||[]).push(id)});
  article({back:["#fuentes","Fuentes"],prev:k>0&&["#fuente-"+ids[k-1],lab(ids[k-1])],next:k<ids.length-1&&["#fuente-"+ids[k+1],lab(ids[k+1])],
    kicker:`<span class="pref" style="background:var(--f6)">FUENTE</span>${[f.autor,f.anio||f["año"]].filter(Boolean).map(esc).join(" · ")}`,
    title:f.label,lead:f.categoria,
    secs:[...secsDe(f),
      [`Fichas que la usan (${cit.length})`,D.ejes.filter(e=>by[e.id]).map(e=>`<h4>${esc(e.label)}</h4><p>${by[e.id].map(chip).join("")}</p>`).join("")]],
    rail:railH([["Citada en",`${cit.length} fichas de ${Object.keys(by).length} ejes`],["Ejes",D.ejes.filter(e=>by[e.id]).map(ejeChip).join("")],["Enlace",f.url?`<a href="${esc(f.url)}" rel="noopener" target="_blank">${esc(f.url)}</a>`:""]])})};

VIEWS.externa=()=>{const x=X(sel.x);if(!x){$("#main").innerHTML=`<p>Esta ficha no está en el atlas.</p>`;return}
  const cit=back(x.id);
  article({back:["#inicio","Inicio"],kicker:`<span class="pref" style="background:${pcol(x.id)}">${esc(pinfo(x.id)[0])}</span>Ficha de otro atlas`,title:x.label,lead:x.categoria,
    secs:[["Dónde vive",`<p>Esta ficha pertenece a ${(x.atlas||[]).map(a=>`<a href="../${encodeURIComponent(a)}/index.html#f-${encodeURIComponent(x.id)}"><strong>${esc(D.titulos[a]||a)}</strong></a>`).join(", ")||"otro atlas"}. Aquí solo aparece como puente: su texto completo está en ese atlas.</p>`],["Fichas de este atlas que la enlazan",`<p>${cit.map(chip).join("")}</p>`]],
    rail:railH([["Atlas",(x.atlas||[]).map(a=>`<a class="chip" href="../${encodeURIComponent(a)}/index.html#f-${encodeURIComponent(x.id)}">${esc(D.titulos[a]||a)} ↗</a>`).join("")]])})};

/* ---------- fuentes ---------- */
VIEWS.fuentes=()=>{const ids=Object.keys(D.fuentes).sort((a,b)=>back(b).length-back(a).length);
  $("#main").innerHTML=`<h2>Fuentes</h2><p>De dónde sale cada ficha. Ordenadas por número de fichas que las citan.</p>
  <div class="grid"><ul class="list" id="lst">${ids.map((id,k)=>{const f=D.fuentes[id];return `<li><a href="#fuente-${id}" data-id="${id}"><span class="num">${back(id).length}</span><span><b>${esc(f.label)}</b><span class="mut">${inl(f.categoria)}</span></span></a></li>`}).join("")}</ul><aside class="card side"><h3 style="margin-top:0">Cómo leerlo</h3><p>El número es cuántas fichas usan esa fuente. Abre una fuente para ver sus fichas agrupadas por eje.</p><p class="mut small">Las fuentes viven en el repositorio de contenido como fichas FUENTE-. Una fuente marcada «sin verificar» todavía no se ha contrastado con el original.</p></aside></div>`};

/* ---------- cruces eje × eje ---------- */
VIEWS.cruces=()=>{const E=D.ejes,n=E.length,M=E.map(()=>E.map(()=>[]));const ix={};E.forEach((e,i)=>ix[e.id]=i);
  Object.values(D.fichas).forEach(f=>(f.conectado||[]).forEach(t=>{const g=D.fichas[t];if(!g||g.eje===f.eje)return;const a=ix[f.eje],b=ix[g.eje];if(a==null||b==null)return;const i=Math.min(a,b),j=Math.max(a,b);M[i][j].push([f.id,t])}));
  let max=1;for(let i=0;i<n;i++)for(let j=i+1;j<n;j++)max=Math.max(max,M[i][j].length);
  const cell=(i,j)=>{if(i===j)return `<span style="background:var(--zone2)">·</span>`;const a=Math.min(i,j),b=Math.max(i,j),c=M[a][b].length;return `<a href="javascript:void 0" data-c="${a}-${b}" title="${esc(E[a].label)} × ${esc(E[b].label)}: ${c} enlaces" style="background:color-mix(in srgb,var(--por) ${Math.round(8+85*c/max)}%,var(--bg));color:${c/max>.5?"#fff":"var(--ink)"}">${c||""}</a>`};
  const top=[];for(let i=0;i<n;i++)for(let j=i+1;j<n;j++)top.push([i,j,M[i][j].length]);top.sort((a,b)=>b[2]-a[2]);
  $("#main").innerHTML=`<h2>Cruces entre ejes</h2><p>Cada casilla cuenta los enlaces entre fichas de dos ejes distintos. Cuanto más oscura, más se tocan. Pulsa una casilla para ver qué fichas hacen de puente.</p>
  <div class="grid"><div class="plate heatwrap"><div class="heat" style="grid-template-columns:minmax(9em,1.4fr) repeat(${n},minmax(30px,1fr))"><span></span>${E.map(e=>`<span class="ch">${esc(e.label)}</span>`).join("")}${E.map((e,i)=>`<a class="rh" href="#eje-${e.id}">${esc(e.label)}</a>${E.map((_,j)=>cell(i,j)).join("")}`).join("")}</div></div>
  <aside class="card side" id="sd"></aside></div>`;
  const show=(a,b)=>{$$(".heat a[data-c]").forEach(x=>x.setAttribute("aria-current",x.dataset.c===a+"-"+b));const P=M[a][b];
    $("#sd").innerHTML=`<p class="mut small" style="margin:0">${P.length} enlaces</p><h3 style="margin-top:4px">${esc(E[a].label)} × ${esc(E[b].label)}</h3>${P.length?P.map(([x,y])=>`<p style="margin:0;padding:6px 0;border-bottom:1px solid var(--line)">${chip(x)}<span class="mut">↔</span> ${chip(y)}</p>`).join(""):`<p>Estos dos ejes no se enlazan todavía. Puede ser un hueco a explorar.</p>`}`};
  $$(".heat a[data-c]").forEach(x=>x.onclick=()=>{const [a,b]=x.dataset.c.split("-").map(Number);show(a,b)});
  if(top.length)show(top[0][0],top[0][1])};

/* ---------- láminas (ciclo) ---------- */
VIEWS.lamina=()=>{const l=D.laminas.find(x=>x.id===sel.lam);
  $("#main").innerHTML=`<h2>${esc(l.label)}</h2>${l.descripcion?`<p class="lead">${inl(l.descripcion)}</p>`:""}
  <div class="grid"><div><div class="plate fig sq"><svg id="cyc" class="cyc" role="img" aria-label="${esc(l.label)}"></svg></div>${l.nota?`<p class="warn" style="margin-top:12px">${inl(l.nota)}</p>`:""}</div><aside class="card side" id="sd"></aside></div>`;
  const side=id=>{const f=D.fichas[id];$$("#cyc .n").forEach(g=>g.classList.toggle("on",g.dataset.id===id));
    $("#sd").innerHTML=`<p class="mut small" style="margin:0"><span class="dot" style="background:${pcol(id)}"></span>${esc(pinfo(id)[0])} · ${esc(EJE[f.eje].label)}</p><h3 style="margin-top:4px;font-size:22px">${esc(f.label)}</h3><p>${inl(f.categoria)}</p>${f.que?`<div class="small">${md(clip(f.que,500))}</div>`:""}<p><a class="btn" href="#f-${id}">Abrir ficha</a></p>${(f.conectado||[]).length?`<h4>Conectado con</h4><p>${f.conectado.map(chip).join("")}</p>`:""}`};
  fig("cyc",(s,W,H)=>{const N=l.nodos,n=N.length,cx=W/2,cy=H/2,r=Math.max(24,Math.min(44,Math.min(W,H)*.065)),R=Math.min(W/2-95,H/2-r-36);
    const P=N.map((id,i)=>{const a=-Math.PI/2+i*2*Math.PI/n;return [cx+R*Math.cos(a),cy+R*Math.sin(a),a]});
    let h=`<defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0L10,5L0,10z" fill="var(--mut)"/></marker></defs>`;
    h+=`<circle cx="${cx}" cy="${cy}" r="${R}" fill="none" stroke="var(--line)" stroke-dasharray="3 5"/>`;
    P.forEach((p,i)=>{const q=P[(i+1)%n],a0=p[2]+r/R*1.25,a1=q[2]-r/R*1.25+(i===n-1?2*Math.PI:0);
      h+=`<path d="M${cx+R*Math.cos(a0)},${cy+R*Math.sin(a0)} A${R},${R} 0 0 1 ${cx+R*Math.cos(a1)},${cy+R*Math.sin(a1)}" fill="none" stroke="var(--mut)" stroke-width="1.6" marker-end="url(#ah)"/>`});
    if(l.centro){const f=D.fichas[l.centro];const rc=Math.min(R*.42,r*1.7),fs=Math.max(10,Math.min(15,(2*rc-14)/(f.short.length*.56)));h+=`<g class="n" data-id="${l.centro}" tabindex="0" role="button" aria-label="${esc(f.label)}"><circle cx="${cx}" cy="${cy}" r="${rc}" fill="var(--zone)" stroke="${pcol(l.centro)}" stroke-width="2"/><text x="${cx}" y="${cy}" text-anchor="middle" dominant-baseline="middle" font-size="${fs}" fill="var(--ink)">${esc(f.short)}</text></g>`}
    N.forEach((id,i)=>{const [x,y,a]=P[i],f=D.fichas[id],lx=x,ly=y+r+18,anc="middle",dy=0;
      h+=`<g class="n" data-id="${id}" tabindex="0" role="button" aria-label="${esc(f.label)}"><circle cx="${x}" cy="${y}" r="${r}" fill="${pcol(id)}" stroke="var(--bg)" stroke-width="2"/><text x="${x}" y="${y}" text-anchor="middle" dominant-baseline="middle" fill="#fff" font-size="${Math.max(14,r*.55)}">${i+1}</text><text x="${lx}" y="${ly+dy}" text-anchor="${anc}" font-size="14" fill="var(--ink)" paint-order="stroke" stroke="var(--zone2)" stroke-width="4">${esc(f.short)}</text></g>`});
    s.setAttribute("viewBox",`0 0 ${W} ${H}`);s.innerHTML=h;
    s.querySelectorAll(".n").forEach(g=>{g.onclick=()=>side(g.dataset.id);g.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();side(g.dataset.id)}}});
    side(($("#cyc .n.on")||{dataset:{}}).dataset.id||l.nodos[0])});
  side(l.nodos[0])};

/* ---------- grafo ---------- */
VIEWS.grafo=()=>{const used=[...new Set(Object.keys(D.fichas).map(id=>pinfo(id)[0]))];
  $("#main").innerHTML=`<h2>Grafo del atlas</h2><p>Todas las fichas, agrupadas por eje y enlazadas entre sí. Arrastra, acerca con la rueda o los dedos, y pulsa un nodo para ver su resumen.</p>
  <div class="key"><span><span class="dot" style="background:var(--ink)"></span>Eje</span>${used.map(p=>`<span><span class="dot" style="background:${Object.values(PREF).find(x=>x[0]===p)[1]}"></span>${esc(p)}</span>`).join("")}${Object.keys(D.externas).length?`<span><span class="dot" style="background:var(--bg);border:1px dashed var(--mut)"></span>Otro atlas</span>`:""}</div>
  <div class="grid"><div class="plate fig" style="min-height:600px"><svg id="gf" aria-label="Grafo de relaciones del atlas"></svg></div><aside class="card side" id="gp"><p class="mut">Pulsa un nodo.</p></aside></div>`;
  const go=()=>fig("gf",drawGraph);if(window.d3)go();else{const sc=document.createElement("script");sc.src="app/d3.min.js";sc.onload=go;sc.onerror=()=>{$("#gp").innerHTML=`<p>No se pudo cargar la librería del grafo. El resto del atlas funciona igual.</p>`};document.head.appendChild(sc)}};
function drawGraph(s,W,H){const d3=window.d3,N=[],E=[];
  D.ejes.forEach(e=>{N.push({id:"AXIS::"+e.id,t:"eje",lab:e.label,c:"var(--ink)",r:13,e:e.id});e.fichas.forEach(id=>E.push(["AXIS::"+e.id,id,1]))});
  Object.values(D.fichas).forEach(f=>{N.push({id:f.id,t:"f",lab:f.short,c:pcol(f.id),r:5+Math.min(6,Math.sqrt(back(f.id).length+(f.conectado||[]).length)),e:f.eje});(f.conectado||[]).forEach(t=>E.push([f.id,t,0]))});
  Object.values(D.externas).forEach(x=>N.push({id:x.id,t:"x",lab:x.short,c:"var(--bg)",r:6}));
  const ids=new Set(N.map(n=>n.id)),seen=new Set(),L=[];E.forEach(([a,b,st])=>{if(!ids.has(a)||!ids.has(b))return;const k=a<b?a+"|"+b:b+"|"+a;if(seen.has(k))return;seen.add(k);L.push({source:a,target:b,st})});
  const svg=d3.select(s);svg.selectAll("*").remove();svg.attr("viewBox",`0 0 ${W} ${H}`);const g=svg.append("g");
  const lk=g.append("g").selectAll("line").data(L).join("line").attr("stroke",d=>d.st?"var(--line)":"color-mix(in srgb,var(--por) 30%,transparent)").attr("stroke-width",d=>d.st?1:1.1);
  const nd=g.append("g").selectAll("g").data(N).join("g").attr("class","node").attr("tabindex",0).attr("role","button").attr("aria-label",d=>d.lab);
  nd.append("circle").attr("r",d=>d.r).attr("fill",d=>d.c).attr("stroke",d=>d.t==="x"?"var(--mut)":"var(--bg)").attr("stroke-dasharray",d=>d.t==="x"?"2 2":null).attr("stroke-width",1.5);
  const tx=nd.append("text").text(d=>d.lab).attr("x",d=>d.r+4).attr("y",4).attr("font-size",d=>d.t==="eje"?14:11).attr("font-weight",d=>d.t==="eje"?600:400).attr("fill","var(--ink)").attr("paint-order","stroke").attr("stroke","var(--zone2)").attr("stroke-width",3).attr("display",d=>d.t==="eje"?null:"none");
  const pick=d=>{hideTip();const nb=new Set([d.id]);L.forEach(l=>{if(l.source.id===d.id)nb.add(l.target.id);if(l.target.id===d.id)nb.add(l.source.id)});
    nd.attr("opacity",x=>nb.has(x.id)?1:.12);tx.attr("display",x=>nb.has(x.id)||x.t==="eje"?null:"none");lk.attr("stroke-opacity",l=>l.source.id===d.id||l.target.id===d.id?1:.15).attr("stroke",l=>l.source.id===d.id||l.target.id===d.id?"var(--por)":l.st?"var(--line)":"color-mix(in srgb,var(--por) 30%,transparent)");
    const rel=[...nb].filter(x=>x!==d.id&&!x.startsWith("AXIS::"));
    if(d.t==="eje"){const e=EJE[d.e];$("#gp").innerHTML=`<p class="mut small" style="margin:0">Eje · ${e.fichas.length} fichas</p><h3 style="margin-top:4px">${esc(e.label)}</h3><p>${inl(e.categoria||"")}</p><p><a class="btn" href="#eje-${e.id}">Abrir eje</a></p><h4>Fichas</h4><p>${e.fichas.map(chip).join("")}</p>`;return}
    const f=F(d.id)||X(d.id);$("#gp").innerHTML=`<p class="mut small" style="margin:0"><span class="dot" style="background:${pcol(d.id)}"></span>${esc(pinfo(d.id)[0])}${d.e?" · "+esc(EJE[d.e].label):" · otro atlas"}</p><h3 style="margin-top:4px">${esc(f.label)}</h3><p>${inl(f.categoria)}</p><p><a class="btn" href="${href(d.id)}">Abrir ficha</a></p>${rel.length?`<h4>Conectado con</h4><p>${rel.map(chip).join("")}</p>`:""}`};
  nd.on("mouseenter",(e,d)=>showTip(e,d.lab)).on("mouseleave",hideTip).on("click",(e,d)=>pick(d)).on("keydown",(e,d)=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();pick(d)}});
  svg.on("click",e=>{if(e.target===s){nd.attr("opacity",1);tx.attr("display",x=>x.t==="eje"?null:"none");lk.attr("stroke-opacity",1).attr("stroke",l=>l.st?"var(--line)":"color-mix(in srgb,var(--por) 30%,transparent)")}});
  const ne=D.ejes.length,ang={};D.ejes.forEach((e,i)=>ang[e.id]=-Math.PI/2+i*2*Math.PI/ne);const RR=Math.min(W,H)*.3;
  const tgt=d=>d.e!=null&&ang[d.e]!=null?[W/2+RR*Math.cos(ang[d.e]),H/2+RR*Math.sin(ang[d.e])]:[W/2,H/2];
  const sim=d3.forceSimulation(N).force("link",d3.forceLink(L).id(d=>d.id).distance(l=>l.st?34:70).strength(l=>l.st?.5:.04)).force("charge",d3.forceManyBody().strength(d=>d.t==="eje"?-260:-40)).force("x",d3.forceX(d=>tgt(d)[0]).strength(d=>d.t==="eje"?.5:.06)).force("y",d3.forceY(d=>tgt(d)[1]).strength(d=>d.t==="eje"?.5:.06)).force("col",d3.forceCollide(d=>d.r+3));
  nd.call(d3.drag().on("start",(e,d)=>{if(!e.active)sim.alphaTarget(.2).restart();d.fx=d.x;d.fy=d.y}).on("drag",(e,d)=>{d.fx=e.x;d.fy=e.y}).on("end",(e,d)=>{if(!e.active)sim.alphaTarget(0);d.fx=null;d.fy=null}));
  if(matchMedia("(prefers-reduced-motion: reduce)").matches){sim.stop();for(let i=0;i<300;i++)sim.tick()}
  const tick=()=>{lk.attr("x1",d=>d.source.x).attr("y1",d=>d.source.y).attr("x2",d=>d.target.x).attr("y2",d=>d.target.y);nd.attr("transform",d=>`translate(${d.x},${d.y})`)};
  const zm=d3.zoom().scaleExtent([.25,4]).on("zoom",e=>g.attr("transform",e.transform));svg.call(zm);
  let fitted=false;const fit=()=>{if(fitted)return;fitted=true;const xs=N.map(d=>d.x),ys=N.map(d=>d.y),x0=Math.min(...xs)-20,x1=Math.max(...xs)+130,y0=Math.min(...ys)-20,y1=Math.max(...ys)+20,k=Math.min(1.2,W/(x1-x0),H/(y1-y0));svg.transition().duration(400).call(zm.transform,d3.zoomIdentity.translate(W/2-k*(x0+x1)/2,H/2-k*(y0+y1)/2).scale(k))};
  sim.on("tick",()=>{tick();if(sim.alpha()<.08)fit()}).on("end",fit);tick();if(sim.alpha()<.08)fit()}

/* ---------- búsqueda ---------- */
function search(q){q=norm(q).trim();if(q.length<2)return [];const out=[];
  D.ejes.forEach(e=>{const s=norm(e.label+" "+(e.categoria||""));if(s.includes(q))out.push([norm(e.label).includes(q)?0:2,"#eje-"+e.id,"Eje",e.label])});
  [...Object.values(D.fichas),...Object.values(D.fuentes)].forEach(f=>{const t=norm(f.label+" "+f.short+" "+f.id);let sc=t.includes(q)?1:norm([f.categoria,f.que,f.contexto,f.concepto,f.definicion].join(" ")).includes(q)?3:-1;if(sc>=0)out.push([sc,href(f.id),pinfo(f.id)[0],f.label])});
  return out.sort((a,b)=>a[0]-b[0]||a[3].localeCompare(b[3])).slice(0,30)}
function wireSearch(){const q=$("#q"),r=$("#res");
  q.addEventListener("input",()=>{const R=search(q.value);r.hidden=!q.value.trim();r.innerHTML=R.length?R.map(([_,h,k,t])=>`<a href="${h}"><span class="mut small">${esc(k)}</span> · ${esc(t)}</a>`).join(""):`<p class="mut small" style="padding:8px 12px;margin:0">Nada con «${esc(q.value)}».</p>`});
  q.addEventListener("keydown",e=>{if(e.key==="Enter"){const a=r.querySelector("a");if(a){location.hash=a.getAttribute("href");r.hidden=true;q.blur()}}if(e.key==="Escape"){r.hidden=true;q.blur()}});
  r.addEventListener("click",e=>{if(e.target.closest("a")){r.hidden=true;q.value=""}});
  document.addEventListener("click",e=>{if(!e.target.closest(".srch"))r.hidden=true})}

/* ---------- rutas ---------- */
function route(){const h=decodeURIComponent(location.hash.slice(1))||"inicio";let v=h,m,ej=null;
  if((m=h.match(/^eje-(.+)$/))&&EJE[m[1]]){sel.eje=m[1];v="eje";ej=m[1]}
  else if((m=h.match(/^f-(.+)$/))&&D.fichas[m[1]]){sel.f=m[1];v="ficha";ej=D.fichas[m[1]].eje}
  else if((m=h.match(/^fuente-(.+)$/))&&D.fuentes[m[1]]){sel.fu=m[1];v="fuente"}
  else if(m=h.match(/^x-(.+)$/)){sel.x=m[1];v="externa"}
  else if((m=h.match(/^lam-(.+)$/))&&(D.laminas||[]).some(l=>l.id===m[1])){sel.lam=m[1];v="lamina"}
  else if(!["inicio","grafo","cruces","fuentes"].includes(h)){v="inicio"}
  nav(v==="fuente"?"fuentes":v==="lamina"?"lam-"+sel.lam:v==="externa"?"grafo":v,ej);
  VIEWS[v]();hideTip();
  document.title=D.atlas.nombre+(v==="inicio"?(D.atlas.titulo?" — "+D.atlas.titulo:""):" · "+(v==="eje"?EJE[sel.eje].label:v==="ficha"?D.fichas[sel.f].short:v==="fuente"?D.fuentes[sel.fu].short:v==="lamina"?D.laminas.find(l=>l.id===sel.lam).label:v==="cruces"?"Cruces":v==="fuentes"?"Fuentes":v==="grafo"?"Grafo":lab(sel.x)))}
addEventListener("hashchange",()=>{route();scrollTo(0,0)});
(window.ATLAS_DATA?Promise.resolve(window.ATLAS_DATA):fetch("content/atlas.json").then(r=>{if(!r.ok)throw new Error("atlas.json "+r.status);return r.json()})).then(j=>{D=j;D.laminas=D.laminas||[];index();wireSearch();route()})
  .catch(e=>{$("#main").innerHTML=`<p>No se pudo cargar el contenido (${esc(e.message)}). Recarga la página.</p>`});
}
