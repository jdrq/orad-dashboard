/* =============================================================================
   chatbot.js — Asistente ORAD (burbuja flotante, nivel 1: preguntas guiadas)
   Sin IA externa y sin servidor: responde SOLO con cifras de los archivos del dashboard
   (data/resumen.json, cierres.json, alertas.json, estado.json). Lo que no entiende,
   lo dice y ofrece las opciones. Nunca inventa cifras. Todo texto se inserta con
   textContent (sin innerHTML), así que los datos no pueden inyectar código.
   ============================================================================= */
(function () {
  "use strict";
  var MESES = ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","setiembre","octubre","noviembre","diciembre"];
  var D = { r: null, c: null, a: null, e: null }, cargado = false, cargando = null;

  /* ---------- utilidades ---------- */
  function norm(t) { return String(t).toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9ñ ]/g, " ").replace(/\s+/g, " ").trim(); }
  function nombreMes(m) { return MESES[m - 1].charAt(0).toUpperCase() + MESES[m - 1].slice(1); }
  function S(v) { return (v < 0 ? "-" : "") + "S/ " + Math.abs(Math.round(v)).toLocaleString("en-US"); }
  function M(v) { return "S/ " + (v / 1e6).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " millones"; }
  function P(v) { return Number(v).toFixed(1) + "%"; }
  function F(iso) { var p = String(iso).split("-"); return p[2] + "/" + p[1] + "/" + p[0]; }
  function tiene(q, lista) { return lista.some(function (k) { return (" " + q + " ").indexOf(" " + k) >= 0; }); }
  function recorte(s, n) { s = String(s); return s.length > n ? s.slice(0, n).replace(/\s+\S*$/, "") + "…" : s; }
  function corto(n) { return String(n).replace(/^(REGION LAMBAYEQUE ?-? ?|GOB\. REG\. (DPTO\. )?LAMBAYEQUE ?-? ?)/i, "").trim() || n; }

  function cargar() {
    if (cargado) return Promise.resolve();
    if (cargando) return cargando;
    function leer(ruta) {
      return fetch(ruta + "?" + Date.now(), { cache: "no-store" })
        .then(function (r) { if (!r.ok) throw new Error(ruta); return r.json(); })
        .catch(function () { return null; });
    }
    cargando = Promise.all([leer("data/resumen.json"), leer("data/cierres.json"), leer("data/alertas.json"), leer("data/estado.json")])
      .then(function (v) { D.r = v[0]; D.c = v[1]; D.a = v[2]; D.e = v[3]; cargado = true; });
    return cargando;
  }

  /* ---------- respuestas: cada una devuelve {t: texto, chips: [...]} ---------- */
  var PIE = "Cifras de Consulta Amigable del MEF, solo proyectos.";
  var SIN = { t: "Todavía no puedo leer los datos (puede ser un problema de conexión). Prueba de nuevo en un momento." };

  function rEjecucion() {
    if (!D.r) return SIN;
    var p = D.r.pliego, a = D.r.dia_anterior, t = "Al " + F(D.r.fecha_consulta_mef) + ", el Gobierno Regional de Lambayeque (Pliego 452) tiene:\n" +
      "• PIM: " + M(p.pim) + "\n• Certificado: " + M(p.certificacion) + "\n• Comprometido (anual): " + M(p.compromiso_anual) +
      "\n• Devengado: " + M(p.devengado) + " (" + P(p.avance_pct) + " del PIM)\n• Girado: " + M(p.girado);
    if (a) t += "\n\nDesde la consulta del " + F(a.fecha) + " el devengado varió en " + S(p.devengado - a.devengado) + ".";
    return { t: t + "\n\n" + PIE };
  }
  function rSaldo() {
    if (!D.r) return SIN;
    var p = D.r.pliego, ue = D.r.ue.slice().sort(function (x, y) { return (y.pim - y.devengado) - (x.pim - x.devengado); }).slice(0, 3);
    return { t: "Quedan " + M(p.pim - p.devengado) + " por devengar (PIM menos devengado) al " + F(D.r.fecha_consulta_mef) + ".\n\nLas unidades con mayor saldo:\n" +
      ue.map(function (u) { return "• " + corto(u.nombre) + ": " + M(u.pim - u.devengado); }).join("\n") };
  }
  function rUEs() {
    if (!D.r) return SIN;
    return { t: "Avance por unidad ejecutora al " + F(D.r.fecha_consulta_mef) + " (devengado / PIM):\n" +
      D.r.ue.map(function (u) { return "• " + corto(u.nombre) + ": " + P(u.avance_pct) + " (PIM " + M(u.pim) + ")"; }).join("\n") +
      "\n\nEl Pliego en conjunto va en " + P(D.r.pliego.avance_pct) + ".", chips: ["¿Qué alertas hay?"] };
  }
  var ALIAS = [["sede central", "001-855"], ["olmos", "002-1133"], ["peot", "002-1133"], ["agricultura", "100-856"], ["transporte", "200-857"],
               ["hospital regional", "403-1422"], ["belen", "402-1002"], ["mercedes", "401-1001"], ["portuaria", "004-1496"], ["educacion", "304-1697"], ["salud", "400-860"]];
  function rUnaUE(cod) {
    var u = D.r.ue.filter(function (x) { return x.codigo === cod; })[0];
    if (!u) return rUEs();
    return { t: corto(u.nombre) + " (" + u.codigo + ") al " + F(D.r.fecha_consulta_mef) + ":\n• PIM: " + S(u.pim) + "\n• Certificado: " + S(u.certificacion) +
      "\n• Devengado: " + S(u.devengado) + " (" + P(u.avance_pct) + ")\n• Girado: " + S(u.girado) + "\n• Por devengar: " + S(u.pim - u.devengado) };
  }
  function rAlertas() {
    if (!D.a) return SIN;
    var a = D.a, altas = a.alertas.filter(function (x) { return x.nivel === "alta"; });
    var t = "Al " + F(a.fecha_consulta_mef) + " hay " + a.total + " alertas de ejecución, " + a.altas + " de nivel alto.\n";
    if (altas.length) t += "\nNivel alto:\n" + altas.slice(0, 6).map(function (x) { return "• " + recorte(corto(x.ambito), 70) + ": " + x.mensaje; }).join("\n");
    if (altas.length > 6) t += "\n… y " + (altas.length - 6) + " más.";
    return { t: t + "\n\nLos umbrales son criterios internos de seguimiento, no normativos. El detalle está en data/alertas.md del repositorio." };
  }
  function rRanking() {
    if (!D.a || !D.a.ranking_gores || !D.a.ranking_gores.actual) return SIN;
    var r = D.a.ranking_gores, t = "Por avance de ejecución (solo proyectos), Lambayeque ocupa el puesto " + r.actual.puesto + " de " + r.actual.total + " gobiernos regionales al " + F(r.actual.fecha) + " (" + P(r.actual.avance_pct) + ").";
    if (r.anterior) t += "\nEl " + F(r.anterior.fecha) + " ocupaba el puesto " + r.anterior.puesto + ".";
    if (D.r && D.r.gores) t += "\n\nLos tres primeros: " + D.r.gores.slice(0, 3).map(function (g) { return g.nombre.replace("GOBIERNO REGIONAL DEL DEPARTAMENTO DE ", "").replace("GOBIERNO REGIONAL DE ", "") + " (" + P(g.avance_pct) + ")"; }).join(", ") + ".";
    return { t: t };
  }
  function rLista(titulo, lista, n) {
    if (!D.r) return SIN;
    return { t: titulo + " al " + F(D.r.fecha_consulta_mef) + " (las " + n + " con mayor PIM):\n" +
      lista.slice(0, n).map(function (x) { return "• " + x.nombre + ": PIM " + M(x.pim) + ", avance " + P(x.avance_pct); }).join("\n") };
  }
  function rMes(m, sede) {
    if (!D.c) return SIN;
    var k = sede ? "sede_central" : "pliego", lista = D.c[k], d = lista[m - 1];
    if (!d || m > D.c.ultimo_mes_cerrado) return { t: nombreMes(m) + " todavía no está cerrado. El último mes cerrado es " + nombreMes(D.c.ultimo_mes_cerrado) + "." };
    var ac = lista.slice(0, m).reduce(function (s, x) { return s + x.devengado; }, 0);
    var t = "Cierre de " + nombreMes(m) + " " + D.c.anio + " — " + (sede ? "Sede Central" : "Pliego 452") + ":\n• Devengado del mes: " + S(d.devengado) +
      "\n• Devengado acumulado (enero a " + MESES[m - 1] + "): " + S(ac);
    if (d.pim) t += " (" + P(ac / d.pim * 100) + " del PIM de " + S(d.pim) + ", " + String(d.pim_origen).replace("(referencial)", "— referencial") + ")";
    else t += "\n• Porcentaje de avance: no disponible, falta el PIM al cierre de ese mes";
    t += "\n• Certificación del mes: " + S(d.certificacion) + "; girado del mes: " + S(d.girado);
    if (D.e && D.e.cierre_mensual && D.e.cierre_mensual.ultimo_mes_cerrado === m && D.e.cierre_mensual.provisional) t += "\n\n" + nombreMes(m) + " está provisional hasta el " + F(D.e.cierre_mensual.revisar_desde) + ": el MEF puede reclasificar montos.";
    return { t: t + "\n\nUn monto negativo en el mes indica una rebaja neta." };
  }
  function rMesesChips() {
    if (!D.c) return SIN;
    var chips = [];
    for (var m = D.c.ultimo_mes_cerrado; m >= 1 && chips.length < 6; m--) chips.push("Cierre de " + nombreMes(m));
    return { t: "¿De qué mes? Elige uno o escríbelo (por ejemplo: «cierre de octubre» o «cierre de octubre sede central»).", chips: chips };
  }
  function rEstado() {
    if (!D.e) return SIN;
    var e = D.e, t = "Los datos del dashboard corresponden a la consulta del MEF del " + F(e.fecha_consulta_mef) + ". " + e.archivos.validos + " de " + e.archivos.esperados + " archivos pasaron la validación.";
    if (e.cierre_mensual && e.cierre_mensual.ultimo_mes_cerrado) t += "\nÚltimo mes cerrado: " + nombreMes(e.cierre_mensual.ultimo_mes_cerrado) + (e.cierre_mensual.provisional ? " (provisional hasta el " + F(e.cierre_mensual.revisar_desde) + ")." : " (confirmado).");
    if (e.calidad) t += "\nControles de calidad: " + e.calidad.revisados + " verificaciones, " + e.calidad.alertas + " alertas, " + e.calidad.avisos + " avisos.";
    return { t: t + "\n\nSe actualiza todos los días hacia las 7:00 y 12:00 (hora de Lima)." };
  }
  var GLOSARIO = [
    ["pia", "PIA (Presupuesto Institucional de Apertura): el presupuesto con el que se inicia el año."],
    ["pim", "PIM (Presupuesto Institucional Modificado): el presupuesto vigente, con las modificaciones del año. Es la base para calcular el avance."],
    ["certificacion", "Certificación: la reserva de crédito presupuestal que garantiza que hay recursos para un gasto."],
    ["compromiso", "Compromiso: el acuerdo formal con un proveedor o contrato por un monto, ya con cargo al presupuesto."],
    ["devengado", "Devengado: el reconocimiento de la obligación de pago por un bien, servicio u obra ya recibido. Es el indicador principal de ejecución."],
    ["girado", "Girado: el pago efectivamente realizado de lo devengado."],
    ["avance", "Avance: devengado dividido entre el PIM, en porcentaje."]
  ];
  function rGlosario(q) {
    var hit = GLOSARIO.filter(function (g) { return tiene(q, [g[0]]); });
    if (hit.length === 1) return { t: hit[0][1] };
    return { t: GLOSARIO.map(function (g) { return "• " + g[1]; }).join("\n") };
  }
  function rAyuda() {
    return { t: "Soy el asistente del dashboard ORAD. Respondo con las cifras publicadas aquí; no uso inteligencia artificial, así que solo entiendo estos temas. Elige uno o escríbelo con tus palabras.", chips: CHIPS };
  }
  var CHIPS = ["¿Cuánto se ha devengado?", "¿Cuánto falta por devengar?", "Avance por unidad ejecutora", "¿Qué alertas hay?", "¿Cómo cerró un mes?", "Puesto entre gobiernos regionales", "¿Qué significa PIM?", "¿Los datos están al día?"];

  /* ---------- interpretación de la pregunta ---------- */
  function responder(texto) {
    var q = norm(texto);
    if (!q) return rAyuda();
    var mes = 0, i;
    for (i = 0; i < MESES.length; i++) if (q.indexOf(MESES[i]) >= 0) mes = i + 1;
    if (q.indexOf("septiembre") >= 0) mes = 9;
    var sede = tiene(q, ["sede"]);
    if (tiene(q, ["cierre", "cerro", "cerrar", "cerrado"])) return mes ? rMes(mes, sede) : rMesesChips();
    if (mes && tiene(q, ["mes", "devengado", "ejecucion", "ejecuto", "como"])) return rMes(mes, sede);
    if (tiene(q, ["que significa", "significa", "que es", "definicion", "glosario", "pia"]) ) return rGlosario(q);
    for (i = 0; i < ALIAS.length; i++) if (q.indexOf(ALIAS[i][0]) >= 0 && D.r) return rUnaUE(ALIAS[i][1]);
    if (tiene(q, ["alerta", "riesgo", "problema", "rezag", "sin devengado", "detenido"])) return rAlertas();
    if (tiene(q, ["puesto", "ranking", "posicion", "lugar", "gobiernos regionales", "comparacion", "comparado"])) return rRanking();
    if (tiene(q, ["falta", "saldo", "por devengar", "queda"])) return rSaldo();
    if (tiene(q, ["unidad", "unidades", "ue", "ejecutora"])) return rUEs();
    if (tiene(q, ["rubro", "fuente de financiamiento", "fuentes"])) return D.r ? rLista("Ejecución por fuente (rubro)", D.r.rubro, 6) : SIN;
    if (tiene(q, ["funcion", "funciones", "sector"])) return D.r ? rLista("Ejecución por función", D.r.funcion, 5) : SIN;
    if (tiene(q, ["actualiz", "al dia", "confiable", "fecha", "estado", "dato", "datos", "validacion", "calidad", "cuando"])) return rEstado();
    if (tiene(q, ["devengad", "avance", "ejecucion", "ejecutado", "cuanto", "pim", "certific", "girado", "resumen", "como va", "como vamos", "total"])) return rEjecucion();
    if (tiene(q, ["glosario", "significa", "termino"]) || tiene(q, ["certificacion", "compromiso", "girado", "devengado"])) return rGlosario(q);
    if (tiene(q, ["hola", "buenas", "ayuda", "ayudame", "que puedes", "opciones", "menu"])) return rAyuda();
    return { t: "No tengo una respuesta para eso. Solo puedo responder sobre las cifras de este dashboard (ejecución, saldo, unidades ejecutoras, cierres mensuales, alertas, ranking y significado de términos).", chips: CHIPS };
  }

  /* ---------- interfaz ---------- */
  var css = "" +
    "#orBot{position:fixed;left:18px;bottom:18px;z-index:9990;font-family:'Barlow',Arial,sans-serif}" +
    "#orBotBtn{width:56px;height:56px;border-radius:50%;border:0;background:#5a1414;color:#FFD166;font-size:26px;cursor:pointer;box-shadow:0 4px 14px rgba(0,0,0,.35)}" +
    "#orBotBtn:hover{background:#7a1f1f}#orBotBtn:focus-visible,#orBotIn:focus-visible,.orChip:focus-visible{outline:3px solid #e8821e;outline-offset:2px}" +
    "#orBotPanel{display:none;position:absolute;left:0;bottom:68px;width:min(360px,calc(100vw - 36px));height:min(520px,calc(100vh - 110px));background:#fff;border-radius:14px;box-shadow:0 8px 30px rgba(0,0,0,.35);overflow:hidden;flex-direction:column}" +
    "#orBot.abierto #orBotPanel{display:flex}" +
    "#orBotHead{background:#5a1414;color:#fff;padding:10px 14px;display:flex;justify-content:space-between;align-items:center}" +
    "#orBotHead b{font:800 17px 'Barlow Condensed',sans-serif;text-transform:uppercase;letter-spacing:.04em}#orBotHead small{display:block;font-size:11px;opacity:.8}" +
    "#orBotX{background:transparent;border:0;color:#fff;font-size:20px;cursor:pointer}" +
    "#orBotMsgs{flex:1;overflow:auto;padding:12px;background:#f6f4f2;display:flex;flex-direction:column;gap:8px}" +
    ".orM{max-width:88%;padding:8px 11px;border-radius:12px;font-size:13.5px;line-height:1.4;white-space:pre-wrap;word-wrap:break-word}" +
    ".orM.b{background:#fff;color:#222;border:1px solid #e2dcd6;align-self:flex-start}.orM.u{background:#5a1414;color:#fff;align-self:flex-end}" +
    ".orChips{display:flex;flex-wrap:wrap;gap:6px}.orChip{border:1px solid #5a1414;background:#fff;color:#5a1414;border-radius:16px;padding:5px 11px;font-size:12.5px;cursor:pointer}" +
    ".orChip:hover{background:#5a1414;color:#FFD166}" +
    "#orBotForm{display:flex;gap:6px;padding:8px;border-top:1px solid #e2dcd6;background:#fff}" +
    "#orBotIn{flex:1;border:1px solid #c9c2bb;border-radius:18px;padding:8px 12px;font-size:14px}" +
    "#orBotSend{border:0;background:#e8821e;color:#3a1107;font-weight:800;border-radius:18px;padding:0 14px;cursor:pointer}" +
    "@media print{#orBot{display:none!important}}";

  function el(tag, props, hijos) { var e = document.createElement(tag); for (var k in props) e[k] = props[k]; (hijos || []).forEach(function (h) { e.appendChild(h); }); return e; }

  function iniciar() {
    var st = el("style", { textContent: css }); document.head.appendChild(st);
    var msgs = el("div", { id: "orBotMsgs", role: "log", "aria-live": "polite" });
    var inp = el("input", { id: "orBotIn", type: "text", placeholder: "Escribe tu pregunta…", maxLength: 120, autocomplete: "off", "aria-label": "Escribe tu pregunta" });
    var form = el("form", { id: "orBotForm" }, [inp, el("button", { id: "orBotSend", type: "submit", textContent: "Enviar" })]);
    var btn = el("button", { id: "orBotBtn", type: "button", textContent: "💬", title: "Asistente ORAD", "aria-label": "Abrir el asistente ORAD", "aria-expanded": "false" });
    var x = el("button", { id: "orBotX", type: "button", textContent: "✕", "aria-label": "Cerrar el asistente" });
    var head = el("div", { id: "orBotHead" }, [el("div", {}, [el("b", { textContent: "Asistente ORAD" }), el("small", { textContent: "Responde con las cifras de este dashboard" })]), x]);
    var panel = el("div", { id: "orBotPanel", role: "dialog", "aria-label": "Asistente ORAD" }, [head, msgs, form]);
    var raiz = el("div", { id: "orBot" }, [panel, btn]);
    document.body.appendChild(raiz);

    function bajar() { msgs.scrollTop = msgs.scrollHeight; }
    function burbuja(t, clase) { msgs.appendChild(el("div", { className: "orM " + clase, textContent: t })); bajar(); }
    var hechas = {};
    function chips(lista) {
      lista = lista.filter(function (t) { return !hechas[t]; });
      if (!lista.length) return;
      var c = el("div", { className: "orChips" });
      lista.forEach(function (t) { c.appendChild(el("button", { type: "button", className: "orChip", textContent: t, onclick: function () { preguntar(t); } })); });
      msgs.appendChild(c); bajar();
    }
    function preguntar(t) {
      t = String(t).trim().slice(0, 120); if (!t) return;
      hechas[t] = true;
      Array.prototype.forEach.call(msgs.querySelectorAll(".orChips"), function (c) { c.remove(); });
      burbuja(t, "u");
      cargar().then(function () {
        var r; try { r = responder(t); } catch (e) { r = { t: "Ocurrió un error al leer los datos. Intenta con otra pregunta." }; }
        burbuja(r.t, "b"); chips(r.chips || CHIPS);
      });
    }
    function abrir(v) {
      raiz.classList.toggle("abierto", v); btn.setAttribute("aria-expanded", String(v));
      if (v) { cargar(); if (!msgs.children.length) { burbuja("Hola, soy el asistente del dashboard ORAD. Puedo responder con las cifras publicadas aquí. ¿Qué quieres saber?", "b"); chips(CHIPS); } inp.focus(); }
    }
    btn.onclick = function () { abrir(!raiz.classList.contains("abierto")); };
    x.onclick = function () { abrir(false); btn.focus(); };
    document.addEventListener("keydown", function (e) { if (e.key === "Escape" && raiz.classList.contains("abierto")) { abrir(false); btn.focus(); } });
    form.onsubmit = function (e) { e.preventDefault(); var t = inp.value; inp.value = ""; preguntar(t); };
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar); else iniciar();
  window.__orBotResponder = function (t) { return cargar().then(function () { return responder(t); }); };   // para pruebas
})();
