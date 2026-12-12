/* Company portal: registrations, participants, profile. */
(function () {
  var TN = window.TN, regs = [], hashDone = false;
  function $(id) { return document.getElementById(id); }

  function scheduleText(r) {
    if (r.cohort) return TN.fmtRange(r.cohort.start_date, r.cohort.end_date) + " · " + r.cohort.mode + (r.cohort.location ? " · " + r.cohort.location : "");
    return "Dates to be agreed" + (r.preferred_start ? " · preferred " + r.preferred_start : "") + (r.preferred_mode ? " · " + r.preferred_mode : "");
  }

  function renderStats() {
    var active = regs.filter(function (r) { return r.status === "submitted" || r.status === "confirmed"; });
    var seats = active.reduce(function (a, r) { return a + r.participants_count; }, 0);
    var named = active.reduce(function (a, r) { return a + r.participants.length; }, 0);
    $("stats").innerHTML =
      '<div class="stat"><div class="v">' + active.length + '</div><div class="k">Active registrations</div></div>' +
      '<div class="stat"><div class="v">' + regs.filter(function (r) { return r.status === "confirmed"; }).length + '</div><div class="k">Confirmed</div></div>' +
      '<div class="stat"><div class="v">' + seats + '</div><div class="k">Seats booked</div></div>' +
      '<div class="stat"><div class="v">' + named + "/" + seats + '</div><div class="k">Participants named</div></div>';
    $("reg-count").textContent = regs.length;
  }

  function renderRegs() {
    renderStats();
    if (!regs.length) {
      $("regs").innerHTML = '<div class="empty"><h3>No registrations yet</h3><p>Choose a programme and book seats for your team.</p><a class="btn btn-gold" href="/register">Register for a programme</a></div>';
      return;
    }
    $("regs").innerHTML = regs.map(function (r) {
      var editable = r.status === "submitted" || r.status === "confirmed";
      var named = r.participants.length;
      return '<article class="reg-card" id="reg-' + r.id + '">' +
        '<div class="reg-top"><div>' +
        '<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap"><span class="ref">' + TN.esc(r.ref) + '</span><span class="status ' + r.status + '">' + r.status + "</span></div>" +
        "<h3>" + TN.esc(r.programme_name) + "</h3>" +
        '<div class="sub"><span>' + TN.icon("calendar") + " " + TN.esc(scheduleText(r)) + "</span>" +
        "<span>" + TN.icon("users") + " " + named + " of " + r.participants_count + " participants named</span></div>" +
        '</div><button class="btn btn-outline btn-sm" type="button" data-toggle="' + r.id + '" aria-expanded="false">' + (editable ? "Manage" : "View") + "</button></div>" +
        '<div class="reg-body" id="body-' + r.id + '" hidden>' + body(r, editable) + "</div></article>";
    }).join("");
    if (!hashDone && location.hash && /^#reg-\d+$/.test(location.hash)) { hashDone = true; open(location.hash.slice(5), true); }
  }

  function body(r, editable) {
    var rows = r.participants.slice();
    if (editable && rows.length < r.participants_count) rows.push({ name: "", email: "", job_title: "" });
    var html = "";
    if (r.admin_note) html += '<div class="note"><strong>Note from TriNova:</strong> ' + TN.esc(r.admin_note) + "</div>";
    if (r.objectives) html += '<p class="muted"><strong style="color:var(--text)">Your goals:</strong> ' + TN.esc(r.objectives) + "</p>";
    html += '<h4 style="font-family:var(--sans);font-size:1rem;margin:10px 0 12px">Participants (' + r.participants_count + " seats)</h4>";
    if (!editable) {
      html += rows.length ? '<table class="ptable"><thead><tr><th>Name</th><th>Email</th><th>Job title</th></tr></thead><tbody>' +
        rows.map(function (p) { return "<tr><td>" + TN.esc(p.name) + "</td><td>" + TN.esc(p.email) + "</td><td>" + TN.esc(p.job_title) + "</td></tr>"; }).join("") + "</tbody></table>"
        : '<p class="muted">No participants were named.</p>';
      return html;
    }
    html += '<table class="ptable" data-ptable="' + r.id + '"><thead><tr><th>Full name</th><th>Email</th><th>Job title</th><th><span class="sr-only">Remove</span></th></tr></thead><tbody>' +
      rows.map(prow).join("") + "</tbody></table>" +
      '<details style="margin-top:14px"><summary class="text-link" style="cursor:pointer">Paste a list from a spreadsheet</summary>' +
      '<p class="muted" style="margin:10px 0 6px">One person per line: name, email, job title (comma or tab separated).</p>' +
      '<textarea data-paste="' + r.id + '" style="min-height:100px" placeholder="Ada Obi, ada@company.com, Finance Manager"></textarea>' +
      '<button class="btn btn-outline btn-sm" type="button" data-import="' + r.id + '" style="margin-top:8px">Add to list</button></details>' +
      '<div class="row-actions">' +
      '<button class="btn btn-dark btn-sm" type="button" data-save="' + r.id + '">Save participants</button>' +
      '<button class="btn btn-outline btn-sm" type="button" data-add="' + r.id + '">' + TN.icon("plus") + " Add row</button>" +
      '<span style="flex:1"></span>' +
      '<button class="btn btn-danger btn-sm" type="button" data-cancel="' + r.id + '">Cancel registration</button></div>';
    return html;
  }

  function prow(p) {
    return '<tr><td><input aria-label="Full name" data-k="name" value="' + TN.esc(p.name) + '" maxlength="120"></td>' +
      '<td><input aria-label="Email" data-k="email" type="email" value="' + TN.esc(p.email) + '" maxlength="160"></td>' +
      '<td><input aria-label="Job title" data-k="job_title" value="' + TN.esc(p.job_title) + '" maxlength="100"></td>' +
      '<td><button class="x" type="button" data-remove aria-label="Remove row">&times;</button></td></tr>';
  }

  function find(id) { return regs.filter(function (r) { return String(r.id) === String(id); })[0]; }

  function open(id, scroll) {
    var b = $("body-" + id), t = document.querySelector('[data-toggle="' + id + '"]');
    if (!b) return;
    var willOpen = b.hidden;
    b.hidden = !willOpen;
    t.setAttribute("aria-expanded", willOpen ? "true" : "false");
    t.textContent = willOpen ? "Close" : (find(id).status === "submitted" || find(id).status === "confirmed" ? "Manage" : "View");
    if (scroll) $("reg-" + id).scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function collect(id) {
    var out = [];
    document.querySelectorAll('[data-ptable="' + id + '"] tbody tr').forEach(function (tr) {
      var p = {};
      tr.querySelectorAll("input").forEach(function (i) { p[i.getAttribute("data-k")] = i.value.trim(); });
      if (p.name) out.push(p);
    });
    return out;
  }

  function rowCount(id) { return document.querySelectorAll('[data-ptable="' + id + '"] tbody tr').length; }

  $("regs").addEventListener("click", function (e) {
    var t = e.target.closest("button");
    if (!t) return;
    var id;
    if ((id = t.getAttribute("data-toggle"))) return open(id);
    if (t.hasAttribute("data-remove")) {
      var tb = t.closest("tbody");
      t.closest("tr").remove();
      if (!tb.children.length) tb.insertAdjacentHTML("beforeend", prow({ name: "", email: "", job_title: "" }));
      return;
    }
    if ((id = t.getAttribute("data-add"))) {
      var r = find(id);
      if (rowCount(id) >= r.participants_count) return TN.toast("All " + r.participants_count + " seats have a row. Contact us to add seats.");
      document.querySelector('[data-ptable="' + id + '"] tbody').insertAdjacentHTML("beforeend", prow({ name: "", email: "", job_title: "" }));
      return;
    }
    if ((id = t.getAttribute("data-import"))) {
      var ta = document.querySelector('[data-paste="' + id + '"]'), reg = find(id);
      var current = collect(id);
      var lines = ta.value.split(/\r?\n/).map(function (l) { return l.trim(); }).filter(Boolean);
      var added = 0;
      lines.forEach(function (l) {
        if (current.length >= reg.participants_count) return;
        var parts = l.split(/\t|,/).map(function (s) { return s.trim(); });
        if (!parts[0] || /^(name|full name)$/i.test(parts[0])) return;
        current.push({ name: parts[0], email: parts[1] || "", job_title: parts.slice(2).join(", ") });
        added++;
      });
      var tbody = document.querySelector('[data-ptable="' + id + '"] tbody');
      var rows = current.slice();
      if (rows.length < reg.participants_count) rows.push({ name: "", email: "", job_title: "" });
      tbody.innerHTML = rows.map(prow).join("");
      ta.value = "";
      TN.toast(added + " added" + (lines.length > added ? ". Some lines were skipped (seat limit or blank)." : ". Remember to save."));
      return;
    }
    if ((id = t.getAttribute("data-save"))) {
      t.disabled = true;
      TN.api("/api/registrations/" + id + "/participants", { method: "PUT", body: { participants: collect(id) } }).then(function (upd) {
        regs = regs.map(function (r) { return r.id === upd.id ? upd : r; });
        renderRegs();
        open(id);
        TN.toast("Participants saved.");
      }).catch(function (x) { TN.toast(x.message); t.disabled = false; });
      return;
    }
    if ((id = t.getAttribute("data-cancel"))) {
      var rr = find(id);
      if (!confirm("Cancel registration " + rr.ref + " for " + rr.programme_name + "? Your seats will be released.")) return;
      TN.api("/api/registrations/" + id + "/cancel", { method: "POST" }).then(function () {
        TN.toast("Registration cancelled.");
        load();
      }).catch(function (x) { TN.toast(x.message); });
    }
  });

  function load() {
    return TN.api("/api/registrations").then(function (l) { regs = l; renderRegs(); });
  }

  // tabs
  document.querySelectorAll("[data-tab]").forEach(function (b) {
    b.addEventListener("click", function () {
      document.querySelectorAll("[data-tab]").forEach(function (x) { x.setAttribute("aria-selected", x === b ? "true" : "false"); });
      document.querySelectorAll("[data-panel]").forEach(function (p) { p.hidden = p.getAttribute("data-panel") !== b.getAttribute("data-tab"); });
    });
  });

  $("logout").addEventListener("click", function () {
    TN.api("/api/auth/logout", { method: "POST" }).then(function () { location.href = "/"; });
  });

  var FIELDS = { "p-cname": "name", "p-industry": "industry", "p-size": "size", "p-country": "country", "p-city": "city", "p-address": "address", "p-website": "website" };
  $("profile").addEventListener("submit", function (e) {
    e.preventDefault();
    if (!TN.validate(this)) return;
    var company = {};
    Object.keys(FIELDS).forEach(function (k) { company[FIELDS[k]] = $(k).value.trim(); });
    TN.api("/api/me", { method: "PUT", body: { company: company, name: $("p-name").value.trim(), phone: $("p-phone").value.trim(), job_title: $("p-title").value.trim(), kingschat: $("p-kc").value.trim() } })
      .then(function () { TN.setStatus($("profile-status"), "Saved.", "ok"); $("org-name").textContent = company.name; })
      .catch(function (x) { TN.setStatus($("profile-status"), x.message, "bad"); });
  });
  $("pw").addEventListener("submit", function (e) {
    e.preventDefault();
    if (!TN.validate(this)) return;
    TN.api("/api/me/password", { method: "POST", body: { current: $("pw-cur").value, new: $("pw-new").value } })
      .then(function () { TN.setStatus($("pw-status"), "Password updated.", "ok"); $("pw").reset(); })
      .catch(function (x) { TN.setStatus($("pw-status"), x.message, "bad"); });
  });

  TN.me().then(function (m) {
    if (!m.user) { location.replace("/login?next=/portal"); return; }
    if (m.user.role === "admin") { location.replace("/admin"); return; }
    $("org-name").textContent = m.company.name;
    $("hello").textContent = "Welcome, " + m.user.name.split(" ")[0];
    Object.keys(FIELDS).forEach(function (k) { $(k).value = m.company[FIELDS[k]] || ""; });
    $("p-name").value = m.user.name; $("p-title").value = m.user.job_title; $("p-email").value = m.user.email; $("p-phone").value = m.user.phone; $("p-kc").value = m.user.kingschat || "";
    load().catch(function (x) { $("regs").innerHTML = '<p class="alert bad">' + TN.esc(x.message) + "</p>"; });
  });
})();
