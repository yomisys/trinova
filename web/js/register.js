/* Multi-step organisation registration. Signed-in companies skip straight to the programme step. */
(function () {
  var TN = window.TN;
  var qs = new URLSearchParams(location.search);
  var LABELS = { org: "Organisation", contact: "Contact", programme: "Programme", review: "Review" };
  var steps = ["org", "contact", "programme", "review"];
  var idx = 0, programmes = [], signedIn = false;
  var form = document.getElementById("reg-form");
  var errBox = document.getElementById("err");
  var nextBtn = document.getElementById("next"), backBtn = document.getElementById("back");

  function $(id) { return document.getElementById(id); }
  function showErr(msg) { errBox.textContent = msg; errBox.hidden = !msg; if (msg) errBox.scrollIntoView({ behavior: "smooth", block: "center" }); }

  function renderStepper() {
    $("stepper").innerHTML = steps.map(function (s, i) {
      return '<li class="' + (i < idx ? "done" : i === idx ? "on" : "") + '">' + LABELS[s] + "</li>";
    }).join("");
  }

  function go(i) {
    idx = i;
    document.querySelectorAll(".form-step").forEach(function (f) { f.hidden = f.getAttribute("data-step") !== steps[idx]; });
    backBtn.hidden = idx === 0;
    var last = idx === steps.length - 1;
    nextBtn.innerHTML = last ? "Submit registration " + TN.icon("arrow") : "Continue " + TN.icon("arrow");
    nextBtn.className = "btn " + (last ? "btn-gold" : "btn-dark");
    if (steps[idx] === "review") buildSummary();
    renderStepper();
    showErr("");
    var y = $("reg-card").getBoundingClientRect().top + window.scrollY - 90;
    if (window.scrollY > y) window.scrollTo({ top: y, behavior: "smooth" });
  }

  function currentProgramme() {
    var r = form.querySelector('input[name="programme"]:checked');
    return r ? programmes.filter(function (p) { return p.slug === r.value; })[0] : null;
  }
  function currentCohort() {
    var r = form.querySelector('input[name="cohort"]:checked');
    return r ? r.value : "";
  }

  function renderProgrammes() {
    $("prog-choices").innerHTML = programmes.map(function (p) {
      return '<label class="choice"><input type="radio" name="programme" value="' + p.slug + '">' +
        '<span><span class="t">' + TN.esc(p.name) + '</span><br><span class="s">' + TN.esc(p.tier) + " · " + TN.esc(p.duration) + " · " + TN.esc(p.audience) + "</span></span>" +
        '<span class="r"><span class="chip ' + p.sphere + '">' + TN.SPHERE[p.sphere].replace("Transform ", "") + "</span></span></label>";
    }).join("");
    form.querySelectorAll('input[name="programme"]').forEach(function (r) { r.addEventListener("change", function () { renderCohorts(); }); });
  }

  function renderCohorts(preselect) {
    var p = currentProgramme();
    $("cohort-wrap").hidden = !p;
    if (!p) return;
    var html = p.cohorts.map(function (c) {
      var dis = c.bookable ? "" : " disabled";
      return '<label class="choice"><input type="radio" name="cohort" value="' + c.id + '"' + dis + ">" +
        '<span><span class="t">' + TN.esc(c.title) + '</span><br><span class="s">' + TN.esc(TN.fmtRange(c.start_date, c.end_date)) + " · " + TN.esc(c.mode) + (c.location ? " · " + TN.esc(c.location) : "") + "</span></span>" +
        '<span class="r">' + TN.seatsBadge(c) + "</span></label>";
    }).join("");
    html += '<label class="choice"><input type="radio" name="cohort" value="custom"><span><span class="t">Request in-house or other dates</span><br><span class="s">We will agree a schedule and format with you.</span></span></label>';
    $("cohort-choices").innerHTML = html;
    var target = preselect && form.querySelector('input[name="cohort"][value="' + preselect + '"]:not(:disabled)');
    if (target) target.checked = true;
    else if (!p.cohorts.some(function (c) { return c.bookable; })) form.querySelector('input[name="cohort"][value="custom"]').checked = true;
    form.querySelectorAll('input[name="cohort"]').forEach(function (r) { r.addEventListener("change", syncPref); });
    syncPref();
    var max = p.max_participants;
    $("r-count").max = max || 5000;
    $("count-err").textContent = max ? "Enter between 1 and " + max + " participants for this programme." : "Enter how many people will attend.";
  }

  function syncPref() { $("pref-wrap").hidden = currentCohort() !== "custom"; }

  function val(id) { return ($(id).value || "").trim(); }

  function validateStep() {
    var step = steps[idx];
    var fs = form.querySelector('[data-step="' + step + '"]');
    var ok = TN.validate(fs);
    if (step === "contact" && ok && val("u-pw") !== val("u-pw2")) {
      $("u-pw2").closest(".field").classList.add("invalid");
      $("u-pw2").focus();
      ok = false;
    }
    if (step === "programme") {
      if (!currentProgramme()) { showErr("Choose a programme."); return false; }
      if (!currentCohort()) { showErr("Choose a date, or request in-house dates."); return false; }
      var c = cohortObj();
      var n = parseInt(val("r-count"), 10);
      if (ok && c && n > c.seats_left) { showErr("Only " + c.seats_left + " seats are left in that cohort. Reduce the number or choose another date."); return false; }
    }
    if (step === "review" && !$("agree").checked) { showErr("Please confirm the details before submitting."); return false; }
    return ok;
  }

  function cohortObj() {
    var p = currentProgramme(), id = currentCohort();
    if (!p || !id || id === "custom") return null;
    return p.cohorts.filter(function (c) { return String(c.id) === id; })[0];
  }

  function buildSummary() {
    var p = currentProgramme(), c = cohortObj();
    var rows = [];
    if (!signedIn) {
      rows.push(["Organisation", val("c-name") + (val("c-city") ? ", " + val("c-city") : "") + (val("c-country") ? ", " + val("c-country") : "")]);
      rows.push(["Main contact", [val("u-name"), val("u-email"), val("u-phone"), val("u-kc") && "KingsChat " + val("u-kc")].filter(Boolean).join(" · ")]);
    }
    rows.push(["Programme", p.name]);
    rows.push(["Date", c ? c.title + ", " + TN.fmtRange(c.start_date, c.end_date) + " (" + c.mode + (c.location ? ", " + c.location : "") + ")"
      : "In-house or other dates" + (val("r-start") ? ", from " + val("r-start") : "") + (val("r-mode") ? ", " + val("r-mode") : "")]);
    rows.push(["Participants", val("r-count")]);
    if (val("r-obj")) rows.push(["Goals", val("r-obj")]);
    $("summary").innerHTML = rows.map(function (r) { return "<div><strong>" + TN.esc(r[0]) + ":</strong> " + TN.esc(r[1]) + "</div>"; }).join("");
  }

  function payload() {
    var c = currentCohort();
    return {
      programme_slug: currentProgramme().slug,
      cohort_id: c && c !== "custom" ? parseInt(c, 10) : null,
      preferred_mode: c === "custom" ? val("r-mode") : "",
      preferred_start: c === "custom" ? val("r-start") : "",
      participants_count: parseInt(val("r-count"), 10),
      objectives: val("r-obj")
    };
  }

  function submit() {
    nextBtn.disabled = true;
    nextBtn.textContent = "Submitting…";
    var req = signedIn
      ? TN.api("/api/registrations", { method: "POST", body: payload() })
      : TN.api("/api/auth/signup", { method: "POST", body: {
          company: { name: val("c-name"), industry: val("c-industry"), size: val("c-size"), country: val("c-country"), city: val("c-city"), address: val("c-address"), website: val("c-website") },
          contact: { name: val("u-name"), email: val("u-email"), phone: val("u-phone"), job_title: val("u-title"), kingschat: val("u-kc"), password: $("u-pw").value },
          registration: payload()
        } }).then(function (r) { return r.registration; });
    req.then(function (reg) {
      $("reg-card").hidden = true;
      $("done").hidden = false;
      $("done-ref").textContent = reg.ref;
      $("done-portal").href = "/portal#reg-" + reg.id;
      $("title").textContent = "Registration received";
      window.scrollTo({ top: 0, behavior: "smooth" });
    }).catch(function (e) {
      showErr(e.message);
      nextBtn.disabled = false;
      go(idx);
      // jump back to the step that holds the problem
      if (e.status === 409 && /account/.test(e.message)) go(steps.indexOf("contact"));
      else if (e.field && /^contact/.test(e.field)) go(steps.indexOf("contact"));
      else if (e.field && /^company/.test(e.field)) go(steps.indexOf("org"));
      else if (e.status === 409 || e.status === 400) go(steps.indexOf("programme"));
      showErr(e.message);
    });
  }

  form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    if (!validateStep()) return;
    if (idx < steps.length - 1) go(idx + 1);
    else submit();
  });
  backBtn.addEventListener("click", function () { if (idx > 0) go(idx - 1); });
  form.addEventListener("input", function (e) { var f = e.target.closest(".field"); if (f) f.classList.remove("invalid"); });

  Promise.all([TN.api("/api/programmes"), TN.me()]).then(function (res) {
    var list = res[0], m = res[1];
    return Promise.all(list.map(function (p) { return TN.api("/api/programmes/" + p.slug); })).then(function (full) {
      programmes = full;
      if (m.user && m.user.role === "company") {
        signedIn = true;
        steps = ["programme", "review"];
        $("title").textContent = "Register for a programme";
        $("intro").innerHTML = "Booking for <strong>" + TN.esc(m.company.name) + "</strong>. Choose a programme and date. <a href=\"/portal\" style=\"color:var(--gold)\">Back to your portal</a>";
      } else if (m.user && m.user.role === "admin") {
        showErr("You are signed in as an administrator. Sign out to register an organisation.");
      }
      renderProgrammes();
      var pre = qs.get("programme");
      var r = pre && form.querySelector('input[name="programme"][value="' + pre + '"]');
      if (r) { r.checked = true; renderCohorts(qs.get("cohort")); }
      go(0);
    });
  }).catch(function () { showErr("We could not load the programmes. Please refresh the page."); });
})();
