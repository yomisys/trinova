/* Admin desk: overview, registrations, organisations, cohorts, enquiries. */
(function () {
  var TN = window.TN, esc = TN.esc;
  var programmes = [], cohorts = [], regs = [];
  function $(id) { return document.getElementById(id); }
  function ts(t) { var d = new Date(t * 1000); return d.toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" }); }
  function sched(r) {
    if (r.cohort) return esc(TN.fmtRange(r.cohort.start_date, r.cohort.end_date)) + '<div class="muted">' + esc(r.cohort.mode + (r.cohort.location ? " · " + r.cohort.location : "")) + "</div>";
    return '<span class="muted">To be agreed' + (r.preferred_start ? " · " + esc(r.preferred_start) : "") + (r.preferred_mode ? " · " + esc(r.preferred_mode) : "") + "</span>";
  }

  /* ---------- drawer ---------- */
  function openDrawer(html) {
    $("drawer-body").innerHTML = html;
    $("drawer").classList.add("open"); $("drawer-bg").classList.add("open");
    setTimeout(function () { var f = $("drawer").querySelector("select,input,textarea,button:not(.close)"); if (f) f.focus(); }, 50);
  }
  function closeDrawer() { $("drawer").classList.remove("open"); $("drawer-bg").classList.remove("open"); }
  $("drawer-close").addEventListener("click", closeDrawer);
  $("drawer-bg").addEventListener("click", closeDrawer);
  document.addEventListener("keydown", function (e) { if (e.key === "Escape") closeDrawer(); });

  /* ---------- overview ---------- */
  function loadOverview() {
    return TN.api("/api/admin/stats").then(function (s) {
      var r = s.registrations;
      $("stats").innerHTML = [
        [r.submitted, "Awaiting confirmation"], [r.confirmed, "Confirmed"], [s.seats_booked, "Active seats"],
        [s.companies, "Organisations"], [s.open_enquiries, "Open enquiries"]
      ].map(function (x) { return '<div class="stat"><div class="v">' + x[0] + '</div><div class="k">' + x[1] + "</div></div>"; }).join("");
      $("c-enq").textContent = s.open_enquiries || "";
      $("upcoming").innerHTML = s.upcoming.length ? s.upcoming.map(function (c) {
        var pct = Math.min(100, Math.round(c.seats_taken / c.capacity * 100));
        return '<div style="padding:10px 0;border-bottom:1px solid var(--line)"><strong>' + esc(c.programme_name) + "</strong>" +
          '<div class="muted">' + esc(c.title) + " · " + esc(TN.fmtRange(c.start_date, c.end_date)) + " · " + esc(c.mode) + "</div>" +
          '<div class="muted" style="margin-top:4px">' + c.seats_taken + " / " + c.capacity + " seats</div>" +
          '<div class="bar"><i style="width:' + pct + '%"></i></div></div>';
      }).join("") : '<p class="muted">No upcoming cohorts. Add one in the Cohorts tab.</p>';
    });
  }

  /* ---------- registrations ---------- */
  function regRow(r) {
    return '<tr class="click" data-reg="' + r.id + '"><td><strong>' + esc(r.ref) + '</strong><div class="muted">' + ts(r.created_at) + "</div></td>" +
      "<td>" + esc(r.company_name) + '<div class="muted">' + esc(r.contact_name || "") + "</div></td>" +
      "<td>" + esc(r.programme_name) + "</td><td>" + sched(r) + "</td>" +
      "<td>" + r.participants_count + '<div class="muted">' + r.participants_named + " named</div></td>" +
      '<td><span class="status ' + r.status + '">' + r.status + "</span></td></tr>";
  }
  var HEAD = "<thead><tr><th>Reference</th><th>Organisation</th><th>Programme</th><th>Schedule</th><th>Seats</th><th>Status</th></tr></thead>";

  function loadRegs() {
    var q = new URLSearchParams({ q: $("f-q").value.trim(), status: $("f-status").value, programme: $("f-prog").value });
    return TN.api("/api/admin/registrations?" + q).then(function (l) {
      regs = l;
      $("reg-table").innerHTML = HEAD + "<tbody>" + (l.length ? l.map(regRow).join("") : '<tr><td colspan="6" class="muted" style="text-align:center;padding:40px">No registrations match.</td></tr>') + "</tbody>";
    });
  }
  function loadRecent() {
    return TN.api("/api/admin/registrations").then(function (l) {
      $("c-reg").textContent = l.length;
      $("recent").innerHTML = HEAD.replace("<th>Schedule</th>", "").replace("<th>Seats</th>", "") + "<tbody>" +
        (l.length ? l.slice(0, 6).map(function (r) {
          return '<tr class="click" data-reg="' + r.id + '"><td><strong>' + esc(r.ref) + '</strong><div class="muted">' + ts(r.created_at) + "</div></td><td>" + esc(r.company_name) + "</td><td>" + esc(r.programme_name) + '</td><td><span class="status ' + r.status + '">' + r.status + "</span></td></tr>";
        }).join("") : '<tr><td colspan="4" class="muted" style="text-align:center;padding:30px">No registrations yet.</td></tr>') + "</tbody>";
    });
  }

  var tmr;
  $("f-q").addEventListener("input", function () { clearTimeout(tmr); tmr = setTimeout(loadRegs, 250); });
  $("f-status").addEventListener("change", loadRegs);
  $("f-prog").addEventListener("change", loadRegs);

  document.addEventListener("click", function (e) {
    var tr = e.target.closest("[data-reg]");
    if (tr) showReg(tr.getAttribute("data-reg"));
  });

  function showReg(id) {
    TN.api("/api/admin/registrations/" + id).then(function (r) {
      var opts = cohorts.filter(function (c) { return c.programme_slug === r.programme_slug && c.status !== "cancelled"; });
      var co = r.company;
      openDrawer(
        '<p class="eyebrow">' + esc(r.ref) + "</p>" +
        '<h2 id="drawer-title">' + esc(co.name) + "</h2>" +
        '<p><span class="status ' + r.status + '">' + r.status + "</span></p>" +
        '<dl class="kv">' +
        "<dt>Programme</dt><dd>" + esc(r.programme_name) + "</dd>" +
        "<dt>Schedule</dt><dd>" + sched(r) + "</dd>" +
        "<dt>Seats</dt><dd>" + r.participants_count + " (" + r.participants.length + " named)</dd>" +
        "<dt>Contact</dt><dd>" + esc(r.contact_name) + '<br><a href="mailto:' + esc(r.contact_email) + '">' + esc(r.contact_email) + "</a><br>" + esc(r.contact_phone || "") + (r.contact_kingschat ? "<br>KingsChat " + esc(r.contact_kingschat) : "") + "</dd>" +
        "<dt>Organisation</dt><dd>" + esc([co.industry, co.size && co.size + " staff", co.city, co.country].filter(Boolean).join(" · ")) + (co.website ? "<br>" + esc(co.website) : "") + "</dd>" +
        "<dt>Submitted</dt><dd>" + ts(r.created_at) + "</dd>" +
        (r.objectives ? "<dt>Goals</dt><dd>" + esc(r.objectives) + "</dd>" : "") +
        "</dl>" +
        '<form id="reg-edit" class="card" style="box-shadow:none;padding:20px">' +
        '<div class="field" style="margin-bottom:12px"><label for="e-status">Status</label><select id="e-status">' +
        ["submitted", "confirmed", "completed", "cancelled"].map(function (s) { return "<option" + (s === r.status ? " selected" : "") + ">" + s + "</option>"; }).join("") + "</select></div>" +
        '<div class="field" style="margin-bottom:12px"><label for="e-cohort">Cohort</label><select id="e-cohort"><option value="">Not assigned (dates to be agreed)</option>' +
        opts.map(function (c) { return '<option value="' + c.id + '"' + (r.cohort_id === c.id ? " selected" : "") + ">" + esc(c.title + " · " + TN.fmtRange(c.start_date, c.end_date) + " · " + c.seats_left + " left") + "</option>"; }).join("") + "</select></div>" +
        '<div class="field" style="margin-bottom:12px"><label for="e-note">Note to organisation <span class="hint">shown in their portal and in status emails</span></label><textarea id="e-note" style="min-height:90px">' + esc(r.admin_note) + "</textarea></div>" +
        '<button class="btn btn-dark btn-sm" type="submit">Save changes</button><p class="form-status" id="e-status-msg"></p></form>' +
        '<h3 style="margin-top:24px;font-size:1.15rem">Participants</h3>' +
        (r.participants.length ? '<table class="ptable"><thead><tr><th>Name</th><th>Email</th><th>Title</th></tr></thead><tbody>' +
          r.participants.map(function (p) { return "<tr><td>" + esc(p.name) + "</td><td>" + esc(p.email) + "</td><td>" + esc(p.job_title) + "</td></tr>"; }).join("") + "</tbody></table>"
          : '<p class="muted">No participants named yet.</p>')
      );
      $("reg-edit").addEventListener("submit", function (ev) {
        ev.preventDefault();
        var cv = $("e-cohort").value;
        var body = { status: $("e-status").value, admin_note: $("e-note").value };
        if (cv) body.cohort_id = parseInt(cv, 10); else body.clear_cohort = true;
        TN.api("/api/admin/registrations/" + id, { method: "PATCH", body: body }).then(function () {
          TN.toast("Registration updated.");
          closeDrawer();
          refreshAll();
        }).catch(function (x) { TN.setStatus($("e-status-msg"), x.message, "bad"); });
      });
    }).catch(function (x) { TN.toast(x.message); });
  }

  /* ---------- companies ---------- */
  function loadCompanies() {
    return TN.api("/api/admin/companies").then(function (l) {
      $("c-co").textContent = l.length;
      $("co-table").innerHTML = "<thead><tr><th>Organisation</th><th>Contact</th><th>Location</th><th>Registrations</th><th>Joined</th><th></th></tr></thead><tbody>" +
        (l.length ? l.map(function (c) {
          return "<tr><td><strong>" + esc(c.name) + '</strong><div class="muted">' + esc([c.industry, c.size].filter(Boolean).join(" · ")) + "</div></td>" +
            "<td>" + esc(c.contact_name || "") + '<div class="muted"><a href="mailto:' + esc(c.contact_email || "") + '">' + esc(c.contact_email || "") + "</a> " + esc(c.contact_phone || "") + (c.contact_kingschat ? " · KingsChat " + esc(c.contact_kingschat) : "") + "</div></td>" +
            "<td>" + esc([c.city, c.country].filter(Boolean).join(", ")) + "</td><td>" + c.regs + "</td><td>" + ts(c.created_at) + "</td>" +
            '<td><button class="btn btn-outline btn-sm" type="button" data-reset="' + c.id + '" data-name="' + esc(c.name) + '">Reset password</button></td></tr>';
        }).join("") : '<tr><td colspan="6" class="muted" style="text-align:center;padding:40px">No organisations yet.</td></tr>') + "</tbody>";
    });
  }
  $("co-table").addEventListener("click", function (e) {
    var b = e.target.closest("[data-reset]");
    if (!b || !confirm("Reset the sign-in password for " + b.getAttribute("data-name") + "?")) return;
    TN.api("/api/admin/companies/" + b.getAttribute("data-reset") + "/reset-password", { method: "POST" }).then(function (r) {
      openDrawer('<p class="eyebrow">Password reset</p><h2 id="drawer-title">Temporary password</h2><p>Send this to <strong>' + esc(r.email) + "</strong>. They should change it after signing in.</p>" +
        '<p style="font-family:monospace;font-size:1.4rem;background:var(--white);padding:16px;border-radius:10px;border:1px solid var(--line);user-select:all">' + esc(r.temporary_password) + "</p>");
    }).catch(function (x) { TN.toast(x.message); });
  });

  /* ---------- cohorts ---------- */
  function loadCohorts() {
    return TN.api("/api/admin/cohorts").then(function (l) {
      cohorts = l;
      $("cohort-table").innerHTML = "<thead><tr><th>Dates</th><th>Programme</th><th>Cohort</th><th>Mode</th><th>Seats</th><th>Status</th><th></th></tr></thead><tbody>" +
        (l.length ? l.map(function (c) {
          return "<tr><td>" + esc(TN.fmtRange(c.start_date, c.end_date)) + "</td><td>" + esc(c.programme_name) + "</td><td>" + esc(c.title) + "</td>" +
            "<td>" + esc(c.mode) + '<div class="muted">' + esc(c.location) + "</div></td>" +
            "<td>" + c.seats_taken + " / " + c.capacity + '<div class="bar" style="width:90px"><i style="width:' + Math.min(100, Math.round(c.seats_taken / c.capacity * 100)) + '%"></i></div></td>' +
            '<td><span class="status ' + c.status + '">' + c.status + "</span></td>" +
            '<td style="white-space:nowrap"><button class="btn btn-outline btn-sm" data-edit-cohort="' + c.id + '" type="button">Edit</button> ' +
            '<button class="btn btn-danger btn-sm" data-del-cohort="' + c.id + '" type="button">Delete</button></td></tr>';
        }).join("") : '<tr><td colspan="7" class="muted" style="text-align:center;padding:40px">No cohorts yet.</td></tr>') + "</tbody>";
    });
  }
  function cohortForm(c) {
    c = c || { programme_slug: programmes[0] && programmes[0].slug, title: "", start_date: "", end_date: "", mode: "In-person", location: "", capacity: 30, status: "open" };
    openDrawer('<p class="eyebrow">Cohort</p><h2 id="drawer-title">' + (c.id ? "Edit cohort" : "New cohort") + "</h2>" +
      '<form id="cohort-form" novalidate><div class="form-grid">' +
      '<div class="field full"><label for="k-prog">Programme</label><select id="k-prog" required>' + programmes.map(function (p) { return '<option value="' + p.slug + '"' + (p.slug === c.programme_slug ? " selected" : "") + ">" + esc(p.name) + "</option>"; }).join("") + "</select></div>" +
      '<div class="field full"><label for="k-title">Cohort name</label><input id="k-title" value="' + esc(c.title) + '" placeholder="e.g. April Lagos Cohort" required><span class="err">Give the cohort a name.</span></div>' +
      '<div class="field"><label for="k-start">Start date</label><input id="k-start" type="date" value="' + esc(c.start_date) + '" required><span class="err">Choose a start date.</span></div>' +
      '<div class="field"><label for="k-end">End date</label><input id="k-end" type="date" value="' + esc(c.end_date) + '" required><span class="err">Choose an end date.</span></div>' +
      '<div class="field"><label for="k-mode">Mode</label><select id="k-mode">' + ["In-person", "Virtual", "Hybrid"].map(function (m) { return "<option" + (m === c.mode ? " selected" : "") + ">" + m + "</option>"; }).join("") + "</select></div>" +
      '<div class="field"><label for="k-cap">Capacity (seats)</label><input id="k-cap" type="number" min="1" value="' + c.capacity + '" required><span class="err">Enter the number of seats.</span></div>' +
      '<div class="field full"><label for="k-loc">Location</label><input id="k-loc" value="' + esc(c.location) + '" placeholder="e.g. Lagos, Nigeria or Online (Zoom)"></div>' +
      '<div class="field"><label for="k-status">Registration</label><select id="k-status">' + ["open", "closed", "cancelled"].map(function (s) { return "<option" + (s === c.status ? " selected" : "") + ">" + s + "</option>"; }).join("") + "</select></div>" +
      '</div><div class="row-actions"><button class="btn btn-dark" type="submit">Save cohort</button></div><p class="form-status" id="k-msg"></p></form>');
    $("cohort-form").addEventListener("submit", function (e) {
      e.preventDefault();
      if (!TN.validate(this)) return;
      var body = { programme_slug: $("k-prog").value, title: $("k-title").value.trim(), start_date: $("k-start").value, end_date: $("k-end").value,
        mode: $("k-mode").value, location: $("k-loc").value.trim(), capacity: parseInt($("k-cap").value, 10), status: $("k-status").value };
      TN.api("/api/admin/cohorts" + (c.id ? "/" + c.id : ""), { method: c.id ? "PUT" : "POST", body: body }).then(function () {
        TN.toast("Cohort saved."); closeDrawer(); refreshAll();
      }).catch(function (x) { TN.setStatus($("k-msg"), x.message, "bad"); });
    });
  }
  $("new-cohort").addEventListener("click", function () { cohortForm(); });
  $("cohort-table").addEventListener("click", function (e) {
    var b = e.target.closest("button");
    if (!b) return;
    var id = b.getAttribute("data-edit-cohort") || b.getAttribute("data-del-cohort");
    var c = cohorts.filter(function (x) { return String(x.id) === id; })[0];
    if (b.hasAttribute("data-edit-cohort")) return cohortForm(c);
    if (!confirm("Delete " + c.title + "?")) return;
    TN.api("/api/admin/cohorts/" + id, { method: "DELETE" }).then(function () { TN.toast("Cohort deleted."); refreshAll(); }).catch(function (x) { TN.toast(x.message); });
  });

  /* ---------- enquiries ---------- */
  function extra(q) {
    return [q.country, q.sector, q.org_size && q.org_size + " people", q.timeline && "Start: " + q.timeline].filter(Boolean).join(" · ");
  }
  function loadEnquiries() {
    return TN.api("/api/admin/enquiries").then(function (l) {
      $("enq-table").innerHTML = "<thead><tr><th>Received</th><th>Type</th><th>From</th><th>Interest</th><th>Message</th><th></th></tr></thead><tbody>" +
        (l.length ? l.map(function (q) {
          return '<tr style="' + (q.handled ? "opacity:.55" : "") + '"><td>' + ts(q.created_at) + "</td>" +
            '<td><span class="status ' + (q.kind === "proposal" ? "confirmed" : q.kind === "brochure" ? "completed" : "submitted") + '">' + ({ proposal: "Proposal", brochure: "Brochure" }[q.kind] || "Enquiry") + "</span></td>" +
            "<td><strong>" + esc(q.name) + "</strong>" + (q.organization ? '<div class="muted">' + esc(q.organization) + "</div>" : "") +
            '<div class="muted"><a href="mailto:' + esc(q.email) + '">' + esc(q.email) + "</a> " + esc(q.phone) + (q.kingschat ? " · KingsChat " + esc(q.kingschat) : "") + "</div>" +
            (extra(q) ? '<div class="muted">' + esc(extra(q)) + "</div>" : "") + "</td>" +
            "<td>" + esc(q.interest) + '</td><td style="max-width:380px;white-space:pre-wrap">' + esc(q.message) + "</td>" +
            '<td><button class="btn btn-outline btn-sm" type="button" data-enq="' + q.id + '">' + (q.handled ? "Reopen" : "Mark handled") + "</button></td></tr>";
        }).join("") : '<tr><td colspan="6" class="muted" style="text-align:center;padding:40px">No enquiries yet.</td></tr>') + "</tbody>";
    });
  }
  $("enq-table").addEventListener("click", function (e) {
    var b = e.target.closest("[data-enq]");
    if (b) TN.api("/api/admin/enquiries/" + b.getAttribute("data-enq") + "/toggle", { method: "POST" }).then(function () { loadEnquiries(); loadOverview(); });
  });

  /* ---------- shell ---------- */
  function refreshAll() {
    return loadCohorts().then(function () { return Promise.all([loadOverview(), loadRecent(), loadRegs(), loadCompanies(), loadEnquiries()]); })
      .catch(function (x) { TN.toast(x.message); });
  }
  document.querySelectorAll("[data-tab]").forEach(function (b) {
    b.addEventListener("click", function () {
      document.querySelectorAll("[data-tab]").forEach(function (x) { x.setAttribute("aria-selected", x === b ? "true" : "false"); });
      document.querySelectorAll("[data-panel]").forEach(function (p) { p.hidden = p.getAttribute("data-panel") !== b.getAttribute("data-tab"); });
    });
  });
  $("logout").addEventListener("click", function () { TN.api("/api/auth/logout", { method: "POST" }).then(function () { location.href = "/"; }); });

  function start() {
    $("app").hidden = false;
    TN.api("/api/programmes").then(function (l) {
      programmes = l;
      $("f-prog").innerHTML += l.map(function (p) { return '<option value="' + p.slug + '">' + esc(p.name) + "</option>"; }).join("");
      refreshAll();
    });
  }

  $("admin-login").addEventListener("submit", function (e) {
    e.preventDefault();
    if (!TN.validate(this)) return;
    TN.api("/api/auth/login", { method: "POST", body: { email: $("a-email").value, password: $("a-pw").value } }).then(function (r) {
      if (r.role !== "admin") { $("login-err").textContent = "This account is not an administrator."; $("login-err").hidden = false; return; }
      location.reload();
    }).catch(function (x) { $("login-err").textContent = x.message; $("login-err").hidden = false; });
  });

  TN.me().then(function (m) {
    if (m.user && m.user.role === "admin") start();
    else $("gate").hidden = false;
  });
})();
