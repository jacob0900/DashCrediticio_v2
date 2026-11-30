/* =============================================================================
   Capa de movimiento del dashboard (Fase 3 del rediseno visual).

   Reglas: solo transform y opacity; nunca se cambia un dato, un texto ni un
   grafico. Todo valor visible es real: los graficos se descubren con una
   cortina (ya estan dibujados debajo) y los contadores terminan en el texto
   original exacto.

   1. Revelado      bloques que entran al viewport (escalonados)
   2. Cortina       graficos de Plotly y diagrama de arquitectura
   3. Trazo         lineas de ROC, PR y confiabilidad (stroke-dashoffset)
   4. Contadores    KPIs de texto plano cuentan hasta su valor y lo restauran
   5. Tarjeta       la solicitud protagonista: hero, tablas, veredicto, simulador
   6. Scroll        parallax sutil y bucle unico con requestAnimationFrame

   Dash cambia el DOM en cada callback: un MutationObserver vuelve a preparar
   lo nuevo y cada elemento se marca para no animarse dos veces.
   ============================================================================= */
(function () {
  "use strict";

  var REDUCIDO = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var PUNTERO_FINO = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

  /* ---------- 1. Revelado al entrar en pantalla --------------------------- */
  // Grupos que se revelan; los hermanos del mismo grupo se escalonan.
  var GRUPOS = [
    { sel: ".pagina-cabeza > *", paso: 120 },
    { sel: ".kpis > .kpi", paso: 110 },
    { sel: ".seccion-titulo", paso: 0 },
    { sel: ".panel", paso: 100 },
    { sel: ".formula-tarjeta", paso: 120 },
    { sel: ".ecuacion", paso: 90 },
    { sel: ".definiciones > div", paso: 110 },
    { sel: ".limite", paso: 100 },
    { sel: ".lista > li", paso: 80 },
    { sel: ".tabla-simple tbody tr", paso: 60 },
    { sel: ".insight", paso: 0 },
    { sel: ".nd", paso: 0 }
  ];
  // Zonas que cambian con cada callback o que deben quedarse quietas.
  var EXCLUIR = ".filtros, #eda-kpis, #mod-resultado, .dash-table-container, .riel, .barra";

  var vistos = typeof WeakSet === "undefined" ? null : new WeakSet();

  var revelador = new IntersectionObserver(function (entradas) {
    entradas.forEach(function (e) {
      if (!e.isIntersecting) { return; }
      var el = e.target;
      revelador.unobserve(el);
      el.classList.add("mv-anima", "mv-visible");
      el.classList.remove("mv-oculto");
      var d = parseInt(el.style.getPropertyValue("--d") || "0", 10) || 0;
      setTimeout(function () { el.classList.remove("mv-visible", "mv-anima"); el.style.removeProperty("--d"); }, d + 1400);
    });
  }, { threshold: 0.12, rootMargin: "0px 0px -6% 0px" });

  function prepararRevelado() {
    GRUPOS.forEach(function (g) {
      document.querySelectorAll(g.sel).forEach(function (el) {
        if (el.hasAttribute("data-mv") || el.closest(EXCLUIR)) { return; }
        el.setAttribute("data-mv", "1");
        // posicion entre hermanos del mismo grupo (tope de 8 para no esperar de mas)
        var i = 0, h = el.previousElementSibling;
        while (h && i < 8) { if (h.matches(g.sel)) { i++; } h = h.previousElementSibling; }
        el.style.setProperty("--d", (i * g.paso) + "ms");
        el.classList.add("mv-oculto");
        revelador.observe(el);
      });
    });
  }

  /* ---------- 2. Cortina sobre graficos reales ---------------------------- */
  var enVista = typeof WeakSet === "undefined" ? null : new WeakSet();

  var cortinero = new IntersectionObserver(function (entradas) {
    entradas.forEach(function (e) {
      if (!e.isIntersecting) { return; }
      cortinero.unobserve(e.target);
      if (enVista) { enVista.add(e.target); }
      e.target.__enVista = true;
      intentarAbrir(e.target);
    });
  }, { threshold: 0.2 });

  function graficoListo(contenedor) {
    if (contenedor.classList.contains("diagrama-marco")) {
      var img = contenedor.querySelector("img");
      return !img || img.complete;
    }
    var gd = contenedor.querySelector(".js-plotly-plot");
    return !!(gd && gd.data && gd.data.length && gd._fullLayout);
  }

  function intentarAbrir(c) {
    if (!c.__enVista || c.classList.contains("cortina-abierta")) { return; }
    if (!graficoListo(c)) {
      // la figura llega por callback: se reintenta, y a los 5 s se abre igual
      c.__intentos = (c.__intentos || 0) + 1;
      if (c.__intentos < 25) { setTimeout(function () { intentarAbrir(c); }, 200); return; }
    }
    c.classList.add("cortina-abierta");
    trazarLineas(c);
  }

  function prepararCortinas() {
    document.querySelectorAll(".panel .dash-graph, .pestana > .dash-graph, .diagrama-marco").forEach(function (c) {
      if (c.hasAttribute("data-cortina") || c.closest(EXCLUIR)) { return; }
      c.setAttribute("data-cortina", "1");
      c.classList.add("cortina");
      cortinero.observe(c);
    });
  }

  /* ---------- 3. Trazo de lineas (sobre el camino real) -------------------- */
  function trazarLineas(c) {
    var caminos = c.querySelectorAll(".scatterlayer .js-line");
    caminos.forEach(function (p, k) {
      var estilo = window.getComputedStyle(p);
      if (estilo.strokeDasharray && estilo.strokeDasharray !== "none") { return; }   // respeta lineas punteadas
      var largo;
      try { largo = p.getTotalLength(); } catch (err) { return; }
      if (!largo || largo < 20) { return; }
      p.style.strokeDasharray = largo + " " + largo;
      p.style.strokeDashoffset = String(largo);
      p.style.setProperty("--d", (200 + k * 90) + "ms");
      p.getBoundingClientRect();                       // fija el estado inicial antes de animar
      p.classList.add("mv-trazo");
      p.style.strokeDashoffset = "0";
      setTimeout(function () {                         // devuelve la linea a su estilo de Plotly
        p.classList.remove("mv-trazo");
        p.style.strokeDasharray = "";
        p.style.strokeDashoffset = "";
        p.style.removeProperty("--d");
      }, 2200 + k * 90);
    });
  }

  /* ---------- 4. Contadores de KPIs con texto plano ------------------------ */
  // "307,511", "8.07 %", "483": cuentan desde cero y terminan en el texto exacto.
  var NUMERO = /^(\d{1,3}(?:,\d{3})*|\d+)(\.\d+)?(\s?%)?$/;

  var contador = new IntersectionObserver(function (entradas) {
    entradas.forEach(function (e) {
      if (!e.isIntersecting) { return; }
      contador.unobserve(e.target);
      animarNumero(e.target);
    });
  }, { threshold: 0.5 });

  function animarNumero(el) {
    var original = el.__original;
    var m = NUMERO.exec(original);
    if (!m) { return; }
    var dec = m[2] ? m[2].length - 1 : 0;
    var miles = m[1].indexOf(",") >= 0;
    var sufijo = m[3] || "";
    var hasta = parseFloat((m[1] + (m[2] || "")).replace(/,/g, ""));
    var inicio = null, dur = 1200;
    // se escribe en el mismo nodo de texto que maneja React, para no romper sus actualizaciones
    var nodoTexto = el.firstChild;
    if (!nodoTexto || nodoTexto.nodeType !== 3 || el.childNodes.length !== 1) { return; }
    el.classList.add("mv-contando");
    function paso(t) {
      if (nodoTexto.nodeValue !== el.__ultimo || nodoTexto.parentNode !== el) { el.classList.remove("mv-contando"); return; }   // Dash lo cambio: no se toca
      if (inicio === null) { inicio = t; }
      var p = Math.min((t - inicio) / dur, 1);
      var v = hasta * (1 - Math.pow(1 - p, 3));
      var txt = p < 1 ? v.toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec, useGrouping: miles }) + sufijo
                      : original;
      nodoTexto.nodeValue = txt;
      el.__ultimo = txt;
      if (p < 1) { requestAnimationFrame(paso); } else { el.classList.remove("mv-contando"); }
    }
    el.__ultimo = nodoTexto.nodeValue;
    requestAnimationFrame(paso);
  }

  function prepararContadores() {
    document.querySelectorAll(".kpi-valor").forEach(function (el) {
      if (el.hasAttribute("data-mvc") || el.closest(EXCLUIR) || el.querySelector(".contador") || el.children.length) { return; }
      el.setAttribute("data-mvc", "1");
      var texto = (el.textContent || "").trim();
      if (!NUMERO.test(texto)) { return; }
      el.__original = el.textContent;
      contador.observe(el);
    });
  }

  /* ---------- 5. Tarjeta protagonista ------------------------------------- */
  var TABLAS = ["application_train", "bureau", "previous_application", "installments_payments", "POS_CASH_balance"];

  function construirTarjeta(cont) {
    var tipo = cont.getAttribute("data-tarjeta");
    cont.setAttribute("data-listo", "1");
    var envoltura = document.createElement("div");
    // el veredicto toma el tono que declara la pagina (data-tono="bien" si el modelo original gana)
    var tono = cont.getAttribute("data-tono") === "bien" ? " tc-bien" : " tc-mora";
    envoltura.className = "tc tc-" + tipo + (tipo === "veredicto" ? tono : "");
    envoltura.innerHTML =
      '<div class="tc-parallax"><div class="tc-flota"><div class="tc-inclina"><div class="tc-tarjeta">' +
      '<div class="tc-brillo"></div><div class="tc-chip"></div><div class="tc-ondas"><i></i><i></i><i></i></div>' +
      '<div class="tc-numero">&bull;&bull;&bull;&bull; &bull;&bull;&bull;&bull; &bull;&bull;&bull;&bull; &bull;&bull;&bull;&bull;</div>' +
      '<div class="tc-pie"><span>SOLICITUD</span><span>&bull;&bull;/&bull;&bull;</span></div><div class="tc-ribete"></div>' +
      "</div></div></div></div>";
    if (tipo === "tablas") {
      // las hojas salen de detras de la tarjeta, en abanico
      TABLAS.forEach(function (nombre, k) {
        var hoja = document.createElement("div");
        hoja.className = "tc-hoja";
        hoja.textContent = nombre;
        hoja.style.setProperty("--hx", (k % 2 === 0 ? -1 : 1) * (6 + k * 3) + "px");
        hoja.style.setProperty("--hy", (120 + k * 24) + "px");
        hoja.style.setProperty("--hr", ((k - 2) * 1.6) + "deg");
        hoja.style.setProperty("--d", (350 + k * 120) + "ms");
        envoltura.appendChild(hoja);
      });
    }
    cont.appendChild(envoltura);
    if (tipo === "hero" && PUNTERO_FINO && !REDUCIDO) { inclinarConPuntero(cont, envoltura.querySelector(".tc-inclina")); }
    if (tipo === "hero") { envoltura.setAttribute("data-parallax", "0.08"); }
    if (tipo === "simulador") { vigilarDecision(envoltura); }
    tarjetero.observe(cont);
  }

  var tarjetero = new IntersectionObserver(function (entradas) {
    entradas.forEach(function (e) {
      if (!e.isIntersecting) { return; }
      tarjetero.unobserve(e.target);
      var t = e.target.querySelector(".tc");
      if (!t) { return; }
      requestAnimationFrame(function () { t.classList.add("tc-activa"); });
      if (t.classList.contains("tc-hero") && !REDUCIDO) {
        setTimeout(function () { t.classList.add("tc-levita"); }, 1400);
      }
      if (t.classList.contains("tc-veredicto") && !REDUCIDO) {
        // el sello de la escena cae a los 1.1 s y dura 0.9 s: el golpe llega con el
        setTimeout(function () { t.classList.add("tc-golpe"); }, 1450);
      }
    });
  }, { threshold: 0.3 });

  function inclinarConPuntero(zona, capa) {
    zona.addEventListener("pointermove", function (ev) {
      var r = zona.getBoundingClientRect();
      var x = (ev.clientX - r.left) / r.width - 0.5, y = (ev.clientY - r.top) / r.height - 0.5;
      capa.style.setProperty("--ry", (x * 16).toFixed(2) + "deg");
      capa.style.setProperty("--rx", (-y * 16).toFixed(2) + "deg");
    });
    zona.addEventListener("pointerleave", function () {
      capa.style.setProperty("--ry", "0deg");
      capa.style.setProperty("--rx", "0deg");
    });
  }

  // En el simulador, la tarjeta toma el color de la decision que ya muestra el sello.
  function vigilarDecision(tarjeta) {
    function leer() {
      var res = document.getElementById("mod-resultado");
      if (!res) { return; }
      var critico = !!res.querySelector(".sello-critico"), bien = !!res.querySelector(".sello-bien");
      var estado = critico ? "critico" : (bien ? "bien" : "");
      if (estado === tarjeta.__estado) { return; }
      var primera = tarjeta.__estado === undefined;
      tarjeta.__estado = estado;
      var cambiar = function () {
        tarjeta.classList.toggle("tc-critico", critico);
        tarjeta.classList.toggle("tc-bien", bien);
      };
      if (primera || REDUCIDO) { cambiar(); return; }
      tarjeta.classList.remove("tc-gira");
      tarjeta.getBoundingClientRect();
      tarjeta.classList.add("tc-gira");
      setTimeout(cambiar, 450);                        // el color cambia cuando la tarjeta esta de canto
      setTimeout(function () { tarjeta.classList.remove("tc-gira"); }, 950);
    }
    tarjeta.__leer = leer;
    leer();
  }

  function prepararTarjetas() {
    document.querySelectorAll(".tarjeta-escena[data-tarjeta]:not([data-listo])").forEach(construirTarjeta);
    document.querySelectorAll(".tc-simulador").forEach(function (t) { if (t.__leer) { t.__leer(); } });
  }

  /* ---------- 4b. Sellos de la auditoria de fuga ---------------------------- */
  function prepararSellitos() {
    document.querySelectorAll(".tabla-simple td.estado-bien:not([data-mvs])").forEach(function (td, k) {
      td.setAttribute("data-mvs", "1");
      var fila = td.closest("tr");
      var i = fila ? Array.prototype.indexOf.call(fila.parentElement.children, fila) : k;
      td.style.setProperty("--d", (500 + i * 140) + "ms");
      sellador.observe(td);
    });
  }
  var sellador = new IntersectionObserver(function (entradas) {
    entradas.forEach(function (e) {
      if (!e.isIntersecting) { return; }
      sellador.unobserve(e.target);
      e.target.classList.add("mv-sellado");
    });
  }, { threshold: 0.6 });

  /* ---------- 6. Scroll: parallax sutil con un solo bucle ------------------- */
  var pendienteScroll = false;
  function parallax() {
    pendienteScroll = false;
    if (window.innerWidth < 760) { return; }
    var alto = window.innerHeight;
    document.querySelectorAll("[data-parallax]").forEach(function (el) {
      var r = el.getBoundingClientRect();
      if (r.bottom < 0 || r.top > alto) { return; }
      var f = parseFloat(el.getAttribute("data-parallax")) || 0;
      var centro = r.top + r.height / 2 - alto / 2;
      var capa = el.querySelector(".tc-parallax");
      if (capa) { capa.style.setProperty("--py", (centro * f).toFixed(1) + "px"); }
    });
  }
  if (!REDUCIDO) {
    window.addEventListener("scroll", function () {
      if (!pendienteScroll) { pendienteScroll = true; requestAnimationFrame(parallax); }
    }, { passive: true });
  }

  /* ---------- Preparacion (y re-preparacion cuando Dash cambia el DOM) ----- */
  function preparar() {
    prepararTarjetas();
    if (REDUCIDO) { return; }                          // sin revelados, cortinas ni contadores
    prepararRevelado();
    prepararCortinas();
    prepararContadores();
    prepararSellitos();
  }

  var pendiente = false;
  new MutationObserver(function () {
    if (!pendiente) { pendiente = true; requestAnimationFrame(function () { pendiente = false; preparar(); }); }
  }).observe(document.documentElement, { childList: true, subtree: true });

  if (document.readyState !== "loading") { preparar(); } else { document.addEventListener("DOMContentLoaded", preparar); }
})();
