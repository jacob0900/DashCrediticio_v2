/* =============================================================================
   Movimiento del dashboard. Cada animacion revela, compara o enfoca:

   1. Escenas       IntersectionObserver agrega .visible a cada .escena y marca
                    en el riel la escena que se esta leyendo.
   2. Contadores    .contador[data-valor] cuenta desde cero al aparecer; con
                    data-vivo, rueda del valor anterior al nuevo cuando cambia.
   3. Pipeline      SVG que se dibuja nodo a nodo (lo construye este archivo a
                    partir de data-pasos; el trazo lo anima el CSS).
   4. Simplex       triangulo con un punto que viaja a los pesos del modelo.

   Dash monta las paginas despues de cargar este archivo, asi que un
   MutationObserver vuelve a preparar lo que aparezca. Con
   prefers-reduced-motion todo queda en su estado final, sin animar.
   ============================================================================= */
(function () {
  "use strict";

  var REDUCIDO = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var NS = "http://www.w3.org/2000/svg";

  function nodo(etiqueta, atributos, padre, texto) {
    var el = document.createElementNS(NS, etiqueta);
    Object.keys(atributos || {}).forEach(function (k) { el.setAttribute(k, atributos[k]); });
    if (texto !== undefined) { el.textContent = texto; }
    if (padre) { padre.appendChild(el); }
    return el;
  }

  /* ---------- 2. Contadores ------------------------------------------------ */
  function formato(el, valor) {
    var dec = parseInt(el.getAttribute("data-decimales") || "0", 10);
    var txt = valor.toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec });
    return (el.getAttribute("data-prefijo") || "") + txt + (el.getAttribute("data-sufijo") || "");
  }

  function contar(el, desde, hasta, duracion) {
    if (el.__cuadro) { cancelAnimationFrame(el.__cuadro); }
    if (REDUCIDO || desde === hasta) { el.textContent = formato(el, hasta); return; }
    var inicio = null;
    function paso(t) {
      if (inicio === null) { inicio = t; }
      var p = Math.min((t - inicio) / duracion, 1);
      var suave = 1 - Math.pow(1 - p, 3);                       // desacelera al llegar
      el.textContent = formato(el, desde + (hasta - desde) * suave);
      if (p < 1) { el.__cuadro = requestAnimationFrame(paso); }
    }
    el.__cuadro = requestAnimationFrame(paso);
  }

  function valorDe(el) {
    var v = parseFloat(el.getAttribute("data-valor"));
    return isNaN(v) ? null : v;
  }

  function prepararContador(el) {
    el.setAttribute("data-ini", "1");
    var v = valorDe(el);
    if (v === null) { return; }
    el.__valor = v;
    // los de una escena esperan en cero hasta que la escena entra en pantalla
    if (!el.hasAttribute("data-vivo") && !REDUCIDO && el.closest(".escena:not(.visible)")) {
      el.textContent = formato(el, 0);
      el.__pendiente = true;
    }
  }

  function contarEscena(escena) {
    escena.querySelectorAll(".contador").forEach(function (el) {
      if (el.__pendiente) { el.__pendiente = false; contar(el, 0, valorDe(el) || 0, 1200); }   // ritmo de motion.js
    });
  }

  /* ---------- 3. Pipeline --------------------------------------------------- */
  function construirPipeline(el) {
    var pasos;
    try { pasos = JSON.parse(el.getAttribute("data-pasos") || "[]"); } catch (e) { pasos = []; }
    if (!pasos.length) { return; }
    var horizontal = el.clientWidth >= 760;
    el.setAttribute("data-listo", horizontal ? "h" : "v");
    el.textContent = "";
    var n = pasos.length, ancho, alto, puntos = [];
    if (horizontal) {
      ancho = 1120; alto = 150;
      for (var i = 0; i < n; i++) { puntos.push([70 + i * (ancho - 140) / (n - 1), 34]); }
    } else {
      ancho = 360; alto = n * 72 + 10;
      for (var j = 0; j < n; j++) { puntos.push([28, 30 + j * 72]); }
    }
    var lienzo = nodo("svg", { viewBox: "0 0 " + ancho + " " + alto, role: "img",
                               "aria-label": "Proceso en " + n + " pasos: " + pasos.map(function (p) { return p.titulo; }).join(", ") }, el);
    var d = "M" + puntos.map(function (p) { return p[0] + " " + p[1]; }).join(" L");
    nodo("path", { d: d, "class": "pl-base" }, lienzo);
    var trazo = nodo("path", { d: d, "class": "pl-trazo" }, lienzo);
    trazo.style.setProperty("--largo", Math.ceil(trazo.getTotalLength()));
    trazo.style.setProperty("--pasos", n - 1);
    pasos.forEach(function (p, k) {
      var g = nodo("g", { "class": "pl-nodo" + (k === n - 1 ? " pl-final" : "") }, lienzo);
      g.style.setProperty("--k", k);
      var x = puntos[k][0], y = puntos[k][1];
      nodo("circle", { cx: x, cy: y, r: 17 }, g);
      nodo("text", { x: x, y: y + 4.5, "text-anchor": "middle", "class": "pl-numero" }, g, String(k + 1));
      if (horizontal) {
        nodo("text", { x: x, y: y + 48, "text-anchor": "middle", "class": "pl-titulo" }, g, p.titulo);
        nodo("text", { x: x, y: y + 68, "text-anchor": "middle", "class": "pl-detalle" }, g, p.detalle);
      } else {
        nodo("text", { x: x + 32, y: y - 2, "class": "pl-titulo" }, g, p.titulo);
        nodo("text", { x: x + 32, y: y + 17, "class": "pl-detalle" }, g, p.detalle);
      }
    });
  }

  /* ---------- 4. Simplex ---------------------------------------------------- */
  function construirSimplex(el) {
    var datos;
    try { datos = JSON.parse(el.getAttribute("data-vistas") || "[]"); } catch (e) { datos = []; }
    if (datos.length !== 3) { return; }
    el.setAttribute("data-listo", "1");
    el.textContent = "";
    // vertices: arriba, abajo a la izquierda y abajo a la derecha
    var V = [[210, 62], [56, 318], [364, 318]];
    var centro = [(V[0][0] + V[1][0] + V[2][0]) / 3, (V[0][1] + V[1][1] + V[2][1]) / 3];
    var suma = datos.reduce(function (a, v) { return a + v.peso; }, 0) || 1;
    var destino = [0, 0];
    datos.forEach(function (v, i) { destino[0] += V[i][0] * v.peso / suma; destino[1] += V[i][1] * v.peso / suma; });
    var lienzo = nodo("svg", { viewBox: "0 0 420 372", role: "img",
                               "aria-label": "Símplex de pesos: " + datos.map(function (v) { return v.nombre + " " + v.texto; }).join(", ") }, el);
    nodo("polygon", { points: V.map(function (p) { return p.join(","); }).join(" "), "class": "sx-triangulo" }, lienzo);
    V.forEach(function (p) { nodo("line", { x1: centro[0], y1: centro[1], x2: p[0], y2: p[1], "class": "sx-guia" }, lienzo); });
    var rotulos = [[210, 22, "middle"], [56, 344, "middle"], [364, 344, "middle"]];
    datos.forEach(function (v, i) {
      nodo("circle", { cx: V[i][0], cy: V[i][1], r: 4, "class": "sx-vertice" }, lienzo);
      nodo("text", { x: rotulos[i][0], y: rotulos[i][1], "text-anchor": rotulos[i][2], "class": "sx-rotulo" }, lienzo, v.nombre);
      nodo("text", { x: rotulos[i][0], y: rotulos[i][1] + 18, "text-anchor": rotulos[i][2], "class": "sx-peso" }, lienzo, v.texto);
    });
    var movil = nodo("g", { "class": "sx-movil" }, lienzo);
    movil.style.setProperty("--dx", (destino[0] - centro[0]).toFixed(1) + "px");
    movil.style.setProperty("--dy", (destino[1] - centro[1]).toFixed(1) + "px");
    nodo("circle", { cx: centro[0], cy: centro[1], r: 17, "class": "sx-halo" }, movil);
    nodo("circle", { cx: centro[0], cy: centro[1], r: 8, "class": "sx-punto" }, movil);
  }

  /* ---------- 1. Escenas y riel --------------------------------------------- */
  var observador = new IntersectionObserver(function (entradas) {
    entradas.forEach(function (e) {
      if (!e.isIntersecting) { return; }
      e.target.classList.add("visible");
      contarEscena(e.target);
      observador.unobserve(e.target);
    });
  }, { threshold: 0.18 });

  var pendienteRiel = false;
  function actualizarRiel() {
    pendienteRiel = false;
    var escenas = document.querySelectorAll(".escena[id]");
    if (!escenas.length) { return; }
    var corte = window.innerHeight * 0.45, activa = escenas[0];
    escenas.forEach(function (s) { if (s.getBoundingClientRect().top <= corte) { activa = s; } });
    document.querySelectorAll(".riel-punto").forEach(function (a) {
      var es = a.getAttribute("href") === "#" + activa.id;
      a.classList.toggle("activa", es);
      if (es) { a.setAttribute("aria-current", "step"); } else { a.removeAttribute("aria-current"); }
    });
  }
  function pedirRiel() { if (!pendienteRiel) { pendienteRiel = true; requestAnimationFrame(actualizarRiel); } }

  /* ---------- Graficos: altura propia, ancho segun su contenedor -------------- */
  // Cada figura trae su altura; cuando cambia el ancho de su contenedor (ventana,
  // acordeon que se abre, rejilla que pasa a una columna) se le pide a Plotly que
  // vuelva a medir.
  var anchos = typeof ResizeObserver === "undefined" ? null : new ResizeObserver(function (entradas) {
    entradas.forEach(function (e) {
      var ancho = Math.round(e.contentRect.width);
      var grafico = e.target.querySelector(".js-plotly-plot");
      if (!grafico || !window.Plotly || ancho === 0 || e.target.__ancho === ancho) { return; }
      e.target.__ancho = ancho;
      window.Plotly.Plots.resize(grafico);
    });
  });

  /* ---------- Preparacion (y re-preparacion cuando Dash cambia el DOM) ------- */
  // El ResizeObserver avisa al empezar a observar, a menudo antes de que Plotly
  // dibuje; si despues el contenedor no cambia de ancho, el grafico se quedaba en
  // los 700 px por defecto. Aqui se compara el ancho dibujado con el del contenedor
  // cada vez que Dash cambia el DOM.
  function ajustarGraficos() {
    if (!window.Plotly) { return; }
    document.querySelectorAll(".dash-graph").forEach(function (g) {
      var grafico = g.querySelector(".js-plotly-plot");
      var dibujado = grafico && grafico._fullLayout ? Math.round(grafico._fullLayout.width) : null;
      var ancho = Math.round(g.clientWidth);
      var ahora = Date.now();
      if (!(dibujado && ancho > 0 && Math.abs(dibujado - ancho) > 2)) { return; }
      if (g.__ajuste && ahora - g.__ajuste < 400) {
        // Plotly redimensiona de forma asincrona: se vuelve a mirar cuando termine
        if (!g.__reintento) { g.__reintento = setTimeout(function () { g.__reintento = null; ajustarGraficos(); }, 450); }
        return;
      }
      g.__ajuste = ahora;
      g.__ancho = ancho;
      window.Plotly.relayout(grafico, { autosize: true });
      window.Plotly.Plots.resize(grafico);
    });
  }

  function preparar() {
    ajustarGraficos();
    if (anchos) {
      document.querySelectorAll(".dash-graph:not([data-ancho])").forEach(function (g) {
        g.setAttribute("data-ancho", "1");
        anchos.observe(g);
      });
    }
    document.querySelectorAll(".contador:not([data-ini])").forEach(prepararContador);
    document.querySelectorAll(".pipeline[data-pasos]:not([data-listo])").forEach(construirPipeline);
    document.querySelectorAll(".simplex[data-vistas]:not([data-listo])").forEach(construirSimplex);
    document.querySelectorAll(".escena:not([data-obs])").forEach(function (s) {
      s.setAttribute("data-obs", "1");
      if (REDUCIDO) { s.classList.add("visible"); } else { observador.observe(s); }
    });
    pedirRiel();
  }

  var pendiente = false;
  new MutationObserver(function (cambios) {
    cambios.forEach(function (c) {
      // un KPI "vivo" cambio de valor: rueda del anterior al nuevo
      if (c.type === "attributes" && c.target.classList && c.target.classList.contains("contador") && c.target.hasAttribute("data-ini")) {
        var nuevo = valorDe(c.target);
        if (nuevo !== null) {
          var previo = typeof c.target.__valor === "number" ? c.target.__valor : nuevo;
          c.target.__valor = nuevo;
          contar(c.target, previo, nuevo, 500);
        }
      }
    });
    if (!pendiente) { pendiente = true; requestAnimationFrame(function () { pendiente = false; preparar(); }); }
  }).observe(document.documentElement, { childList: true, subtree: true, attributes: true, attributeFilter: ["data-valor"] });

  window.addEventListener("scroll", pedirRiel, { passive: true });
  var espera = null;
  window.addEventListener("resize", function () {
    clearTimeout(espera);
    espera = setTimeout(function () {
      document.querySelectorAll(".pipeline[data-listo]").forEach(function (el) {
        var quiere = el.clientWidth >= 760 ? "h" : "v";
        if (el.getAttribute("data-listo") !== quiere) { construirPipeline(el); }
      });
      pedirRiel();
    }, 180);
  });
  if (document.readyState !== "loading") { preparar(); } else { document.addEventListener("DOMContentLoaded", preparar); }
})();
