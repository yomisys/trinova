"""Build the TriNova brochure PDF from the programme catalogue in app/seed.py.

    python brochure/build.py            -> web/assets/trinova-brochure.pdf (served to brochure requests)

Needs Playwright (Chromium) and an internet connection for the Google fonts.
No prices: fees are quoted per proposal.
"""
import html
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from app.seed import PROGRAMMES  # noqa: E402

OUT_PDF = os.path.join(ROOT, "web", "assets", "trinova-brochure.pdf")
OUT_HTML = os.path.join(ROOT, "brochure", "brochure.html")
e = html.escape

MARK = ('<svg viewBox="0 0 40 40" class="mark"><circle cx="20" cy="20" r="3.4" fill="#e0a83e"/>'
        '<circle cx="20" cy="20" r="8.5" fill="none" stroke="#e0a83e" stroke-width="2.2" stroke-dasharray="40 14" transform="rotate(-60 20 20)"/>'
        '<circle cx="20" cy="20" r="13.5" fill="none" stroke="#2f9b7c" stroke-width="2.2" stroke-dasharray="66 19" transform="rotate(40 20 20)"/>'
        '<circle cx="20" cy="20" r="18.4" fill="none" stroke="#5b7fd1" stroke-width="2.2" stroke-dasharray="92 24" transform="rotate(150 20 20)"/></svg>')

SPHERE = {"people": ("Transform the People", "#e0a83e"), "institutions": ("Transform the Institution", "#2f9b7c"),
          "nations": ("Transform the Nation", "#5b7fd1")}

JOURNEY = [("Renew", "The person", "Mindset, character and personal excellence.", "Introduction to Transformation"),
           ("Multiply", "The leader", "Leaders who think strategically and build other leaders.", "Leadership Pipeline"),
           ("Steward", "The executive", "Vision, culture and the responsible use of influence.", "Executive Transformation"),
           ("Embed", "The enterprise", "Change built into culture, systems and accountability.", "Enterprise-Wide Transformation"),
           ("Rise", "The nation", "Transformed institutions, multiplied across a sector, become national capacity.", "Sector and national engagements")]

PRINCIPLES = [("Character before competence", "Skills fail without the mindset and discipline to apply them. We start with the person."),
              ("Leaders who multiply", "We measure leaders by the leaders they produce, not by the followers they gather."),
              ("Culture by design", "Every organisation has a culture. We help executives choose it deliberately and build it into systems."),
              ("Measured change", "Transformation that is not measured fades. Every enterprise engagement ends with accountability built in."),
              ("Delivered your way", "Retreats, workshops, virtual and hybrid delivery, at our venues or in-house at yours."),
              ("Built for nations", "Transformed people and institutions, multiplied across a sector, become national capacity.")]

OFFERS = [("Training", "Customised programmes", "Any TriNova programme, adapted to your context, language, dates and premises."),
          ("Diagnosis", "Institutional assessment", "A culture and leadership audit that shows the organisation you have and the one you need."),
          ("Leadership", "Executive engagement", "Board and executive retreats, coaching and The Legacy Masterclass for senior leaders."),
          ("Scale", "Sector-wide transformation", "One coordinated programme across many organisations in a sector, region or public service."),
          ("Research", "Research and insights", "Studies on leadership, productivity and human capital that inform policy and strategy."),
          ("Advisory", "Strategic consulting", "Hands-on support to design structures, succession plans and change programmes."),
          ("Partnership", "Long-term partnerships", "Multi-year arrangements with institutions and development partners, with results tracked every year.")]

STEPS = [("Conversation", "We learn your goals, people and constraints."),
         ("Assessment", "Where useful, a short diagnostic of culture and leadership."),
         ("Proposal", "A written plan with scope, schedule, faculty and fee."),
         ("Delivery and measurement", "We deliver, then report the results to your leadership.")]

SECTORS = [
    ("Corporations and multinationals", "Technical experts promoted into management without preparation, and a thin bench of successors at the top.", "Tier 2 for managers, then a Tier 3 retreat for the executive team."),
    ("Banks and financial services", "Fast growth, strict regulation and branch networks that depend on the quality of every unit manager.", "An in-house Leadership Pipeline for branch and unit managers."),
    ("Energy and natural resources", "High-stakes operations where culture, safety and leadership composure are tested under pressure.", "An Executive Transformation retreat, followed by enterprise-wide work."),
    ("Government and the public sector", "Reform agendas that stall because culture and accountability have not changed with the policy.", "The Complete Journey, or a tailored sector engagement."),
    ("Development partners and NGOs", "Capacity-building budgets that need lasting results, not one-off workshops.", "Enterprise-Wide Transformation with measurement built in."),
    ("Schools, universities and training bodies", "Leaders and staff who shape the next generation but rarely receive leadership development themselves.", "Introduction to Transformation for all staff, then the Leadership Pipeline."),
    ("Professional bodies and associations", "Members who want structured, recognised development that goes beyond technical skills.", "Open cohorts for members, or a dedicated cohort for your council."),
    ("Faith-based organisations", "Growing organisations that need the same leadership and management discipline as any institution.", "Introduction to Transformation, then the Leadership Pipeline."),
    ("SMEs and growing businesses", "Founders carrying every decision while the team grows faster than its leaders.", "Seats on open cohorts, starting with Tier 1 or Tier 2."),
]

CSS = """
@page { size: A4; margin: 0; }
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: Manrope, 'Segoe UI', sans-serif; color: #17232d; font-size: 10.5pt; line-height: 1.55; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
.page { width: 210mm; height: 297mm; padding: 20mm 18mm 18mm; position: relative; overflow: hidden; page-break-after: always; background: #f7f4ed; }
.page:last-child { page-break-after: auto; }
.dark { background: #0b1923; color: #e9eef2; }
h1, h2, h3, .serif { font-family: Fraunces, Georgia, serif; font-weight: 600; letter-spacing: -.01em; line-height: 1.12; }
h1 { font-size: 40pt; } h2 { font-size: 25pt; margin-bottom: 5mm; } h3 { font-size: 13pt; margin-bottom: 1.5mm; }
em { font-style: italic; color: #e0a83e; } .dark em { color: #e0a83e; } .page:not(.dark) em { color: #a5761b; }
.eyebrow { font-size: 7.5pt; font-weight: 800; letter-spacing: .2em; text-transform: uppercase; color: #a5761b; margin-bottom: 3mm; }
.dark .eyebrow { color: #e0a83e; }
.lede { font-size: 12pt; line-height: 1.55; }
.muted { color: #5b6a75; } .dark .muted { color: #a9b6c0; }
p + p { margin-top: 3mm; }
.mark { width: 14mm; height: 14mm; }
.foot { position: absolute; left: 18mm; right: 18mm; bottom: 10mm; display: flex; justify-content: space-between; font-size: 7.5pt; color: #8a96a0; border-top: 1px solid #ddd5c4; padding-top: 2.5mm; }
.dark .foot { border-color: rgba(255,255,255,.12); }
.cols { display: grid; grid-template-columns: 1fr 1fr; gap: 10mm; }
.card { background: #fffdf9; border: 1px solid #ddd5c4; border-radius: 3mm; padding: 5mm; }
.dark .card { background: #12293a; border-color: rgba(255,255,255,.1); }
/* cover */
.cover { display: flex; flex-direction: column; justify-content: space-between; padding: 24mm 20mm; }
.cover .brand { display: flex; align-items: center; gap: 4mm; }
.cover .brand b { font-family: Fraunces, Georgia, serif; font-size: 20pt; display: block; line-height: 1; }
.cover .brand small { font-size: 7.5pt; letter-spacing: .25em; text-transform: uppercase; color: #a9b6c0; }
.cover h1 { font-size: 46pt; line-height: 1.05; }
.cover .rings { position: absolute; right: -95mm; bottom: -70mm; width: 210mm; opacity: .55; }
.cover .rings circle { fill: none; }
/* spheres */
.spheres { display: grid; grid-template-columns: repeat(3, 1fr); gap: 5mm; margin-top: 6mm; }
.spheres .card { border-top: 1.2mm solid var(--c); }
.journey { display: grid; grid-template-columns: repeat(5, 1fr); gap: 3mm; align-items: end; margin: 4mm 0 6mm; }
.journey div { background: #fffdf9; border: 1px solid #ddd5c4; border-top: 1mm solid var(--c); border-radius: 2.5mm; padding: 3.5mm; font-size: 8.5pt; }
.journey .goal { background: #0b1923; color: #e9eef2; border-color: #0b1923; border-top-color: #5b7fd1; }
.journey b { font-family: Fraunces, Georgia, serif; font-size: 12.5pt; display: block; margin: 1mm 0; }
.journey small { font-size: 6.5pt; letter-spacing: .14em; text-transform: uppercase; color: #8a96a0; font-weight: 800; }
.journey i { display: block; margin-top: 2mm; font-style: normal; color: #a5761b; font-weight: 700; font-size: 7.5pt; }
.principles { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4mm; }
.principles .card { padding: 3.5mm; font-size: 8.5pt; line-height: 1.45; }
.principles h3 { font-size: 11pt; }
/* programme */
.prog-head { background: #0b1923; color: #e9eef2; margin: -20mm -18mm 8mm; padding: 18mm 18mm 10mm; border-bottom: 1.5mm solid var(--c); }
.prog-head .tier { font-size: 7.5pt; font-weight: 800; letter-spacing: .2em; text-transform: uppercase; color: var(--c); margin-bottom: 3mm; }
.prog-head h1 { font-size: 32pt; margin-bottom: 3mm; }
.prog-head p { font-size: 12pt; color: #c9d3da; font-family: Fraunces, Georgia, serif; font-style: italic; }
.facts { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; margin-bottom: 7mm; }
.facts div { border-left: .8mm solid var(--c); padding: 1mm 0 1mm 3mm; font-size: 9pt; }
.facts dt { font-size: 6.5pt; letter-spacing: .16em; text-transform: uppercase; color: #8a96a0; font-weight: 800; margin-bottom: 1mm; }
ol.mods { list-style: none; counter-reset: m; }
ol.mods li { counter-increment: m; padding: 2.4mm 0; border-bottom: 1px solid #ddd5c4; display: flex; gap: 3mm; font-weight: 600; }
ol.mods li::before { content: counter(m, decimal-leading-zero); font-family: Fraunces, Georgia, serif; color: var(--c); font-weight: 700; min-width: 7mm; }
ul.outs { list-style: none; } ul.outs li { padding: 2mm 0 2mm 6mm; position: relative; }
ul.outs li::before { content: ""; position: absolute; left: 0; top: 3.6mm; width: 2.6mm; height: 2.6mm; border-radius: 50%; background: var(--c); }
.special { margin-top: 7mm; background: #0b1923; color: #f3e3bf; border-radius: 3mm; padding: 5mm 6mm; font-size: 10pt; }
.special b { color: #e0a83e; font-family: Fraunces, Georgia, serif; font-size: 12pt; display: block; margin-bottom: 1mm; }
/* engagements / sectors */
.offers { display: grid; grid-template-columns: 1fr 1fr; gap: 3.5mm; }
.offers .card { padding: 4mm; font-size: 9pt; }
.tag { display: inline-block; font-size: 6.5pt; font-weight: 800; letter-spacing: .14em; text-transform: uppercase; color: #a5761b; margin-bottom: 1mm; }
.steps { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; margin-top: 4mm; }
.steps div { background: #0b1923; color: #e9eef2; border-radius: 2.5mm; padding: 4mm; font-size: 8.5pt; }
.steps b { font-family: Fraunces, Georgia, serif; color: #e0a83e; font-size: 15pt; display: block; }
.steps h3 { font-size: 10.5pt; color: #fff; }
.sectors { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 3.5mm; }
.sectors .card { padding: 4mm; font-size: 8.4pt; }
.sectors h3 { font-size: 10.5pt; margin-bottom: 2mm; }
.lbl { font-size: 6.3pt; letter-spacing: .14em; text-transform: uppercase; color: #a5761b; font-weight: 800; margin-top: 1.5mm; }
.big-quote { font-family: Fraunces, Georgia, serif; font-size: 21pt; line-height: 1.25; }
"""


def foot(n):
    return '<div class="foot"><span>TriNova Institute Ltd &middot; www.trinovainstitute.com</span><span>%d</span></div>' % n


def cover():
    rings = ('<svg class="rings" viewBox="0 0 400 400">'
             '<circle cx="200" cy="200" r="178" stroke="#5b7fd1" stroke-width="3" stroke-dasharray="380 60 120 40 300 220"/>'
             '<circle cx="200" cy="200" r="124" stroke="#2f9b7c" stroke-width="3" stroke-dasharray="260 40 180 50 250"/>'
             '<circle cx="200" cy="200" r="70" stroke="#e0a83e" stroke-width="3" stroke-dasharray="150 30 200 60"/>'
             '<circle cx="200" cy="200" r="16" fill="#e0a83e" style="fill:#e0a83e"/></svg>')
    return ('<section class="page dark cover">' + rings +
            '<div class="brand">' + MARK + '<div><b>TriNova</b><small>Institute</small></div></div>'
            '<div style="position:relative"><p class="eyebrow">Programmes and engagements &middot; 2027</p>'
            '<h1>Transform the People.<br>Transform the Institution.<br><em>Transform the Nation.</em></h1>'
            '<p class="lede muted" style="margin-top:8mm;max-width:120mm">A transformational development institute enabling individuals, teams and organisations '
            'to achieve exceptional performance through deep, sustainable transformation.</p></div>'
            '<p class="muted" style="font-size:9pt">TriNova Institute Ltd &middot; www.trinovainstitute.com</p></section>')


def about(n):
    return ('<section class="page">'
            '<p class="eyebrow">Who we are</p><h2 style="font-size:21pt">Lasting organisational excellence begins with the transformation of people.</h2>'
            '<div class="cols" style="margin-bottom:7mm;font-size:9.5pt"><div><p class="lede" style="font-size:11pt">TriNova is a transformational development institute committed to enabling individuals, teams and organisations '
            'to achieve exceptional performance through deep, sustainable transformation.</p></div>'
            '<div class="muted"><p>We believe that lasting organisational excellence begins with the transformation of people, not merely the introduction of new systems, skills, '
            'technologies or processes.</p><p>Our approach goes beyond conventional training and consulting to address the foundations of human transformation, '
            'setting in motion fundamental and irreversible changes in how people think, function, lead and deliver results.</p></div></div>'
            '<p class="eyebrow">What we offer</p><h2 style="font-size:21pt">Your greatest competitive advantage is your people.</h2>'
            '<div class="cols" style="margin-bottom:7mm;font-size:9.5pt"><div><p class="lede" style="font-size:11pt">TriNova partners with organisations to unlock their greatest competitive advantage, their people, '
            'through transformational development programmes, strategic interventions and institutional capacity-building.</p></div>'
            '<div class="muted"><p>While technology, equipment, processes and consultancy services may be accessible to competing organisations, their people remain their most '
            'distinctive and irreplaceable asset. We therefore place people transformation at the centre of sustainable organisational excellence.</p>'
            '<p>Our methodology is guided by the <b style="color:#17232d">Principle of the Lesser Included in the Greater</b>: identifying and addressing the most consequential drivers of '
            'change, whose transformation produces compounded impact across the organisation. By focusing on what matters most, we create the conditions for improvements '
            'in performance, processes, leadership, productivity and institutional effectiveness to follow.</p></div></div>'
            '<div class="card" style="background:#0b1923;color:#e9eef2;border:0;padding:6mm 7mm"><p class="eyebrow" style="color:#e0a83e">Our promise</p>'
            '<p class="big-quote" style="font-size:16pt">We don&rsquo;t merely equip organisations to do things differently; we enable the transformation of '
            '<em>the people who make organisational excellence possible.</em></p></div>' + foot(n) + '</section>')


def model(n):
    sph = [("people", "Sphere one", "The mindset, character, discipline and personal excellence that every other change depends on.", "Tiers One and Two"),
           ("institutions", "Sphere two", "Executives who shape vision and culture, and enterprises that embed change in their systems.", "Tiers Three and Four"),
           ("nations", "Sphere three", "Transformed people and institutions, multiplied across a sector or country, build national capacity.", "The Complete Journey and sector engagements")]
    cols = {"people": "#e0a83e", "institutions": "#2f9b7c", "nations": "#5b7fd1"}
    s = "".join('<div class="card" style="--c:%s"><p class="tag" style="color:%s">%s</p><h3>%s</h3><p class="muted" style="font-size:8.5pt;line-height:1.45">%s</p>'
                '<p style="font-size:8pt;font-weight:700;margin-top:1.5mm">%s</p></div>' % (cols[k], cols[k], lab, SPHERE[k][0], d, t) for k, lab, d, t in sph)
    jc = ["#e0a83e", "#e0a83e", "#2f9b7c", "#2f9b7c", "#5b7fd1"]
    j = "".join('<div class="%s" style="--c:%s;min-height:%dmm"><small>Stage %s &middot; %s</small><b>%s</b>%s<i>%s</i></div>'
                % ("goal" if i == 4 else "", jc[i], 28 + i * 4, str(i + 1) if i < 4 else "&rarr;", e(w), e(name), e(d), e(prog))
                for i, (name, w, d, prog) in enumerate(JOURNEY))
    p = "".join('<div class="card"><h3>%s</h3><p class="muted">%s</p></div>' % (e(a), e(b)) for a, b in PRINCIPLES)
    return ('<section class="page"><p class="eyebrow">Our model</p><h2 style="font-size:21pt;margin-bottom:3mm">Transformation moves outward, one sphere at a time.</h2>'
            '<p class="lede muted" style="max-width:150mm">Change the person and the institution follows. Change the institution and the nation rises.</p>'
            '<div class="spheres" style="margin-top:4mm">' + s + '</div>'
            '<p class="eyebrow" style="margin-top:6mm">The TriNova Journey</p><div class="journey">' + j + '</div>'
            '<p class="eyebrow">How we work</p><div class="principles">' + p + '</div>' + foot(n) + '</section>')


def overview(n):
    rows = "".join('<tr><td style="color:%s;font-weight:800;font-size:8pt;letter-spacing:.1em;text-transform:uppercase">%s</td><td><b class="serif" style="font-size:11.5pt">%s</b><br>'
                   '<span class="muted">%s</span></td><td>%s</td><td>%s</td></tr>'
                   % (SPHERE[p["sphere"]][1], e(p["tier"]), e(p["name"]), e(p["tagline"]), e(p["audience"]), e(p["duration"])) for p in PROGRAMMES)
    return ('<section class="page"><p class="eyebrow">Programmes</p><h2>Four tiers, one transformation journey.</h2>'
            '<p class="lede muted" style="max-width:155mm;margin-bottom:8mm">Book a single tier, or take your people through the complete four-week journey. '
            'Every programme runs in person, virtually or as a hybrid, on open dates or in-house for your organisation.</p>'
            '<table style="width:100%;border-collapse:collapse;font-size:9pt" cellpadding="0">'
            '<tr style="text-align:left;font-size:6.5pt;letter-spacing:.14em;text-transform:uppercase;color:#8a96a0">'
            '<th style="padding:2mm 0;width:24mm">Tier</th><th>Programme</th><th style="width:48mm">Who it is for</th><th style="width:30mm">Duration</th></tr>'
            + rows.replace("<td", '<td style="padding:4mm 3mm 4mm 0;border-top:1px solid #ddd5c4;vertical-align:top"') +
            '</table><div class="card" style="margin-top:9mm"><h3>Three ways to take part</h3><div class="cols" style="grid-template-columns:1fr 1fr 1fr;gap:5mm;font-size:9pt;margin-top:2mm">'
            '<div><b>Open cohorts</b><p class="muted">Book seats for your people on scheduled dates.</p></div>'
            '<div><b>In-house</b><p class="muted">Any programme delivered for your organisation alone, on your dates and premises.</p></div>'
            '<div><b>Custom engagement</b><p class="muted">A tailored, multi-part engagement designed around your institution.</p></div></div></div>'
            + foot(n) + '</section>')


def programme(p, n):
    c = SPHERE[p["sphere"]][1]
    facts = [("Who it is for", p["audience"]), ("Format", p["format"]), ("Duration", p["duration"]),
             ("Cohort size", "Up to %d participants" % p["max_participants"] if p["max_participants"] else "Scaled to your organisation")]
    f = "".join("<div><dt>%s</dt><dd>%s</dd></div>" % (e(a), e(b)) for a, b in facts)
    mods = "".join("<li>%s</li>" % e(m) for m in p["modules"])
    outs = "".join("<li>%s</li>" % e(o) for o in p["outcomes"])
    sp = ""
    if p["special"]:
        sp = ('<div class="special"><b>The Legacy Masterclass</b>A private session with TriNova&rsquo;s President on vision, influence and legacy, '
              'included in this programme.</div>')
    return ('<section class="page" style="--c:%s"><div class="prog-head"><p class="tier">%s &middot; %s</p><h1>%s</h1><p>%s</p></div>'
            '<p class="eyebrow">Focus</p><p class="lede" style="margin-bottom:7mm">%s</p><dl class="facts">%s</dl>'
            '<div class="cols"><div><p class="eyebrow">What the programme covers</p><ol class="mods">%s</ol></div>'
            '<div><p class="eyebrow">What your organisation gains</p><ul class="outs">%s</ul>%s</div></div>%s</section>'
            % (c, e(p["tier"]), SPHERE[p["sphere"]][0], e(p["name"]), e(p["tagline"]), e(p["focus"]), f, mods, outs, sp, foot(n)))


def engagements(n):
    o = "".join('<div class="card"><span class="tag">%s</span><h3>%s</h3><p class="muted">%s</p></div>' % (e(a), e(b), e(c)) for a, b, c in OFFERS)
    s = "".join('<div><b>0%d</b><h3>%s</h3><p style="color:#a9b6c0">%s</p></div>' % (i + 1, e(a), e(b)) for i, (a, b) in enumerate(STEPS))
    return ('<section class="page"><p class="eyebrow">Engagements, research and consulting</p><h2>Built around your institution, not a catalogue.</h2>'
            '<p class="lede muted" style="max-width:160mm;margin-bottom:6mm">For ministries, large organisations, development partners and whole sectors, we design the engagement '
            'around your goals: assessment first, then the right mix of programmes, advice and measurement. Each can be bought on its own or combined into a single, multi-year engagement.</p>'
            '<div class="offers">' + o + '</div><p class="eyebrow" style="margin-top:8mm">How it works</p><div class="steps">' + s + '</div>' + foot(n) + '</section>')


def sectors(n):
    s = "".join('<div class="card"><h3>%s</h3><p class="lbl">The challenge</p><p class="muted">%s</p><p class="lbl">Where to start</p><p>%s</p></div>'
                % (e(a), e(b), e(c)) for a, b, c in SECTORS)
    return ('<section class="page"><p class="eyebrow">Who we serve</p><h2>Every sector runs on its people.</h2>'
            '<p class="lede muted" style="margin-bottom:7mm">We work with organisations of every size and every background, in every country.</p>'
            '<div class="sectors">' + s + '</div>' + foot(n) + '</section>')


def back():
    steps = [("Register online", "Create your organisation account at www.trinovainstitute.com/register, choose a programme and date, and name your participants."),
             ("Request a proposal", "For in-house, institution-wide or sector programmes, request a written proposal at www.trinovainstitute.com/engagements. "
                                    "We call within two working days and send a proposal within five."),
             ("Speak with us", "Questions about programmes, dates or formats: www.trinovainstitute.com/contact")]
    s = "".join('<div class="card"><h3 style="color:#fff">%s</h3><p class="muted">%s</p></div>' % (e(a), e(b)) for a, b in steps)
    return ('<section class="page dark cover"><div class="brand">' + MARK + '<div><b>TriNova</b><small>Institute</small></div></div>'
            '<div><p class="eyebrow">Getting started</p><h2 style="font-size:30pt;margin-bottom:8mm">Bring TriNova to your organisation.</h2>'
            '<div style="display:grid;gap:4mm">' + s + '</div>'
            '<p class="muted" style="margin-top:6mm;font-size:9pt">Fees are quoted in US dollars, from one global fee schedule, with every proposal.</p></div>'
            '<div><p class="big-quote" style="font-size:17pt">Transform the People. Transform the Institution. <em>Transform the Nation.</em></p>'
            '<p class="muted" style="margin-top:4mm;font-size:9pt">TriNova Institute Ltd &middot; www.trinovainstitute.com</p></div></section>')


def build_html():
    pages = [cover(), about(2), model(3), overview(4)]
    n = 5
    for p in PROGRAMMES:
        pages.append(programme(p, n)); n += 1
    pages += [engagements(n), sectors(n + 1), back()]
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>TriNova Institute brochure</title>'
            '<link href="https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400..700;1,9..144,400..600&family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet">'
            '<style>' + CSS + '</style></head><body>' + "".join(pages) + '</body></html>')


def main():
    doc = build_html()
    with open(OUT_HTML, "w", encoding="utf-8") as f:
        f.write(doc)
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        pg = b.new_page()
        pg.goto("file:///" + OUT_HTML.replace("\\", "/"))
        pg.wait_for_load_state("networkidle")
        pg.evaluate("document.fonts.ready")
        pg.pdf(path=OUT_PDF, format="A4", print_background=True, prefer_css_page_size=True)
        b.close()
    print("wrote", OUT_PDF)


if __name__ == "__main__":
    main()
