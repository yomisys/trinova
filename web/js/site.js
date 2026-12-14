/* TriNova shared UI: header, footer, icons, API helper, reveal, toast. */
(function () {
  document.documentElement.classList.add("js");

  var ICONS = {
    arrow: '<path d="M5 12h14M13 6l6 6-6 6"/>',
    check: '<path d="M4 12.5l5 5L20 6.5"/>',
    calendar: '<rect x="3" y="5" width="18" height="16" rx="1.5"/><path d="M3 10h18M8 3v4M16 3v4"/>',
    users: '<circle cx="9" cy="8" r="3"/><circle cx="17" cy="9" r="2.5"/><path d="M3 20c0-3.3 2.7-6 6-6s6 2.7 6 6"/><path d="M15 14.5c.6-.3 1.3-.5 2-.5 2.8 0 4.5 2.2 4.5 5"/>',
    pin: '<path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
    screen: '<rect x="3" y="4" width="18" height="12" rx="1.5"/><path d="M8 20h8M12 16v4"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    star: '<path d="M12 3l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 17l-5.4 2.9 1-6.1-4.4-4.3 6.1-.9z"/>',
    mail: '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
    phone: '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/>',
    globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/>',
    back: '<path d="M19 12H5M11 6l-6 6 6 6"/>',
    download: '<path d="M12 4v11M7 10l5 5 5-5M5 20h14"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    layers: '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>'
  };
  function icon(name, cls) {
    return '<svg class="i ' + (cls || "") + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (ICONS[name] || "") + "</svg>";
  }

  var MARK = '<svg class="brand-mark" viewBox="0 0 40 40" aria-hidden="true">' +
    '<circle cx="20" cy="20" r="3.4" fill="#e0a83e"/>' +
    '<circle cx="20" cy="20" r="8.5" fill="none" stroke="#e0a83e" stroke-width="2.2" stroke-dasharray="40 14" transform="rotate(-60 20 20)"/>' +
    '<circle cx="20" cy="20" r="13.5" fill="none" stroke="#2f9b7c" stroke-width="2.2" stroke-dasharray="66 19" transform="rotate(40 20 20)"/>' +
    '<circle cx="20" cy="20" r="18.4" fill="none" stroke="#5b7fd1" stroke-width="2.2" stroke-dasharray="92 24" transform="rotate(150 20 20)"/></svg>';

  function brand(sub) {
    return '<a class="brand" href="/" aria-label="TriNova home">' + MARK +
      '<span class="brand-name"><strong>TriNova</strong><small>' + (sub || "Institute") + "</small></span></a>";
  }

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function api(path, opts) {
    opts = opts || {};
    var init = { method: opts.method || "GET", credentials: "same-origin", headers: {} };
    if (opts.body !== undefined) {
      init.headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(opts.body);
    }
    return fetch(path, init).then(function (r) {
      return r.text().then(function (t) {
        var data = null;
        try { data = t ? JSON.parse(t) : null; } catch (e) { data = null; }
        if (!r.ok) {
          var err = new Error((data && data.error) || "Something went wrong (" + r.status + "). Please try again.");
          err.status = r.status;
          err.field = data && data.field;
          throw err;
        }
        return data;
      });
    });
  }

  var meP = null;
  function me() {
    if (!meP) meP = api("/api/me").catch(function () { return { user: null }; });
    return meP;
  }

  var MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  function fmtDate(iso) {
    if (!iso) return "";
    var p = iso.split("-");
    return parseInt(p[2], 10) + " " + MONTHS[parseInt(p[1], 10) - 1] + " " + p[0];
  }
  function fmtRange(a, b) {
    if (!b || a === b) return fmtDate(a);
    var pa = a.split("-"), pb = b.split("-");
    if (pa[0] === pb[0] && pa[1] === pb[1]) return parseInt(pa[2], 10) + "–" + fmtDate(b);
    return fmtDate(a) + " – " + fmtDate(b);
  }
  function seatsBadge(c) {
    if (!c.bookable && c.seats_left <= 0) return '<span class="seats full">Fully booked</span>';
    if (c.status !== "open") return '<span class="seats full">Registration closed</span>';
    var low = c.seats_left <= Math.max(3, Math.round(c.capacity * 0.2));
    return '<span class="seats' + (low ? " low" : "") + '">' + c.seats_left + " of " + c.capacity + " seats left</span>";
  }
  function cohortRow(c, opts) {
    opts = opts || {};
    var p = c.start_date.split("-");
    var act = opts.action === false ? "" :
      '<div class="act">' + (c.bookable
        ? '<a class="btn btn-dark btn-sm" href="/register?programme=' + encodeURIComponent(c.programme_slug) + "&cohort=" + c.id + '">Register ' + icon("arrow") + "</a>"
        : '<a class="btn btn-outline btn-sm" href="/contact?interest=' + encodeURIComponent(opts.programmeName || "") + '">Join waitlist</a>') + "</div>";
    return '<div class="cohort">' +
      '<div class="date"><div class="m">' + MONTHS[parseInt(p[1], 10) - 1] + '</div><div class="d">' + parseInt(p[2], 10) + '</div><div class="y">' + p[0] + "</div></div>" +
      "<div><h4>" + esc(opts.showProgramme ? (c.programme_name || opts.programmeName) + " · " + c.title : c.title) + "</h4>" +
      '<div class="sub"><span>' + icon("calendar") + esc(fmtRange(c.start_date, c.end_date)) + "</span><span>" + icon(c.mode === "Virtual" ? "screen" : "pin") + esc(c.mode) + (c.location ? " · " + esc(c.location) : "") + "</span></div>" +
      seatsBadge(c) + "</div>" + act + "</div>";
  }

  var SPHERE = { people: "Transform the People", institutions: "Transform the Institution", nations: "Transform the Nation" };

  function header() {
    var el = document.querySelector("[data-header]");
    if (!el) return;
    var here = location.pathname.replace(/\/$/, "") || "/";
    function link(href, label) {
      var cur = here === href || (href !== "/" && here.indexOf(href) === 0);
      return '<li><a href="' + href + '"' + (cur ? ' aria-current="page"' : "") + ">" + label + "</a></li>";
    }
    el.outerHTML = '<header class="site-header"><nav class="nav wrap" aria-label="Main">' + brand() +
      '<button class="nav-toggle" aria-expanded="false" aria-controls="nav-links" aria-label="Menu"><span></span></button>' +
      '<ul class="nav-links" id="nav-links">' +
      link("/programmes", "Programmes") + link("/who-we-serve", "Who we serve") + link("/engagements", "Engagements") + link("/about", "About") + link("/contact", "Contact") +
      '<li data-auth><a href="/login">Sign in</a></li>' +
      '<li><a class="btn btn-gold" href="/register">Register your organisation</a></li>' +
      "</ul></nav></header>";
    var t = document.querySelector(".nav-toggle"), l = document.getElementById("nav-links");
    t.addEventListener("click", function () {
      var o = l.classList.toggle("open");
      t.setAttribute("aria-expanded", o ? "true" : "false");
    });
    me().then(function (m) {
      var a = document.querySelector("[data-auth]");
      if (!a || !m.user) return;
      a.innerHTML = m.user.role === "admin" ? '<a href="/admin">Admin</a>' : '<a href="/portal">My portal</a>';
      if (m.user.role === "company") {
        var b = document.querySelector(".nav-links .btn-gold");
        b.textContent = "Register for a programme";
      }
    });
  }

  function footer() {
    var el = document.querySelector("[data-footer]");
    if (!el) return;
    el.outerHTML = '<footer class="site-footer"><div class="wrap"><div class="footer-top"><div>' + brand() +
      "<p>A transformational development institute enabling individuals, teams and organisations to achieve exceptional performance through deep, sustainable transformation.</p></div>" +
      "<div><h4>Programmes</h4><ul>" +
      '<li><a href="/programmes/introduction-to-transformation">Introduction to Transformation</a></li>' +
      '<li><a href="/programmes/leadership-pipeline">Leadership Pipeline</a></li>' +
      '<li><a href="/programmes/executive-transformation">Executive Transformation</a></li>' +
      '<li><a href="/programmes/enterprise-transformation">Enterprise-Wide Transformation</a></li>' +
      '<li><a href="/programmes/complete-transformation-journey">Complete Journey</a></li></ul></div>' +
      "<div><h4>Organisations</h4><ul>" +
      '<li><a href="/register">Register your organisation</a></li><li><a href="/login">Sign in</a></li>' +
      '<li><a href="/portal">Organisation portal</a></li><li><a href="/engagements#proposal">Request a proposal</a></li><li><a href="/brochure">Request the brochure</a></li></ul></div>' +
      "<div><h4>Institute</h4><ul>" +
      '<li><a href="/about">About TriNova</a></li><li><a href="/who-we-serve">Who we serve</a></li><li><a href="/engagements">Engagements, research and consulting</a></li><li><a href="/insights/human-capital">Insights</a></li><li><a href="/contact">Contact</a></li></ul></div>' +
      '</div><div class="footer-bottom"><span>&copy; ' + new Date().getFullYear() + " TriNova Institute Ltd &middot; <a href=\"https://www.trinovainstitute.com\" style=\"text-decoration:none\">www.trinovainstitute.com</a></span>" +
      '<span class="motto">Transform the People. Transform the Institution. Transform the Nation.</span></div></div></footer>';
  }

  function reveal() {
    var els = document.querySelectorAll(".reveal:not(.in)");
    if (!("IntersectionObserver" in window)) { els.forEach(function (e) { e.classList.add("in"); }); return; }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } });
    }, { rootMargin: "0px 0px -8% 0px" });
    els.forEach(function (e) { io.observe(e); });
  }

  var toastT;
  function toast(msg) {
    var t = document.querySelector(".toast");
    if (!t) { t = document.createElement("div"); t.className = "toast"; t.setAttribute("role", "status"); document.body.appendChild(t); }
    t.textContent = msg;
    t.classList.add("show");
    clearTimeout(toastT);
    toastT = setTimeout(function () { t.classList.remove("show"); }, 3200);
  }

  function setStatus(el, msg, kind) {
    if (!el) return;
    el.textContent = msg || "";
    el.className = "form-status" + (kind ? " " + kind : "");
  }

  /* Required-field validation for forms using .field wrappers. */
  function validate(form) {
    var ok = true, first = null;
    form.querySelectorAll(".field").forEach(function (f) {
      var input = f.querySelector("input,select,textarea");
      if (!input || input.closest("[hidden]")) return;
      var bad = !input.checkValidity();
      f.classList.toggle("invalid", bad);
      if (bad) { ok = false; if (!first) first = input; }
    });
    if (first) first.focus();
    return ok;
  }

  window.TN = { api: api, me: me, icon: icon, esc: esc, fmtDate: fmtDate, fmtRange: fmtRange, cohortRow: cohortRow, seatsBadge: seatsBadge, SPHERE: SPHERE, toast: toast, setStatus: setStatus, validate: validate, reveal: reveal, brand: brand };

  header();
  footer();
  document.querySelectorAll("[data-icon]").forEach(function (e) { e.insertAdjacentHTML("beforeend", icon(e.getAttribute("data-icon"))); });
  reveal();
})();
