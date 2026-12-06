"""Programme catalogue and starter cohorts.

Programmes are upserted on every start, so copy edits here reach the live site.
Cohorts are only seeded into an empty table; after that the admin manages them.
"""
import json
import time

PROGRAMMES = [
    {
        "slug": "introduction-to-transformation", "tier": "Tier One", "sort": 1, "sphere": "people",
        "name": "Introduction to Transformation",
        "tagline": "Personal excellence is where every transformation begins.",
        "focus": "Building the mindset, character and personal excellence required for transformation.",
        "audience": "Teams and whole organisations, up to 50 participants per cohort",
        "max_participants": 50, "format": "In-person or virtual workshop", "duration": "Week 1 · Workshop",
        "outcomes": [
            "A shared language for excellence across your team",
            "Sharper personal discipline, focus and time stewardship",
            "Clearer, more persuasive communication at every level",
            "Momentum habits that turn intent into results",
        ],
        "modules": ["The Excellence Mindset", "Leadership Fundamentals", "Communication Alchemy",
                    "The Supremacy of Timeliness", "Mind Management", "Success Momentum and Mastery"],
        "special": "",
    },
    {
        "slug": "leadership-pipeline", "tier": "Tier Two", "sort": 2, "sphere": "people",
        "name": "Leadership Pipeline",
        "tagline": "Leaders who think strategically, build people and drive results.",
        "focus": "Developing leaders who can think strategically, build people and drive results.",
        "audience": "Managers and emerging leaders, up to 30 participants per cohort",
        "max_participants": 30, "format": "2-day intensive retreat or virtual programme", "duration": "Week 2 · 2-day intensive",
        "outcomes": [
            "Leaders who multiply other leaders, not followers",
            "Strategy that translates into team-level priorities",
            "High-performance team practices you can measure",
            "A working succession and mentoring plan",
        ],
        "modules": ["The Leader Worth Multiplying", "Strategic Thinking", "Building High Performance Teams",
                    "Change Management", "Mentoring & Succession", "Mind Management", "Success Momentum and Mastery"],
        "special": "",
    },
    {
        "slug": "executive-transformation", "tier": "Tier Three", "sort": 3, "sphere": "institutions",
        "name": "Executive Transformation",
        "tagline": "Shape vision, influence culture and steward greater responsibility.",
        "focus": "Equipping leaders to shape vision, influence culture and steward greater responsibility.",
        "audience": "Executive cohort of C-suite and senior leaders, up to 15 per cohort",
        "max_participants": 15, "format": "Exclusive 3-day retreat or online", "duration": "Week 3 · 3-day retreat",
        "outcomes": [
            "A compelling vision your organisation can carry",
            "A deliberate culture blueprint, not an accidental one",
            "Composure and clarity in crisis",
            "Stewardship of influence, power and wealth",
        ],
        "modules": ["Visionary Leadership", "Culture Architecture", "Influence & Power", "Crisis & Resilience",
                    "Wealth & Stewardship", "Mind Management", "Success Momentum and Mastery"],
        "special": "Includes The Legacy Masterclass: a private session with TriNova's President on vision, influence and legacy",
    },
    {
        "slug": "enterprise-transformation", "tier": "Tier Four", "sort": 4, "sphere": "institutions",
        "name": "Enterprise-Wide Transformation",
        "tagline": "Embed transformation in your culture, systems and leadership.",
        "focus": "Embedding transformation across the entire organisation, its culture, systems and leadership.",
        "audience": "Entire organisations, scaled to your size",
        "max_participants": None, "format": "Exclusive 3-day retreat or online virtual programme", "duration": "Week 4 · 3-day retreat",
        "outcomes": [
            "A clear audit of the culture you have and the one you need",
            "Leadership aligned behind one transformation agenda",
            "Training that cascades to every level of the organisation",
            "Measures and accountability that make change stick",
        ],
        "modules": ["Culture Audit", "Leadership Alignment", "Cascade Training", "Systems Integration",
                    "Measurement & Accountability", "Mind Management", "Success Momentum and Mastery"],
        "special": "Includes The Legacy Masterclass: a private session with TriNova's President on vision, influence and legacy",
    },
    {
        "slug": "complete-transformation-journey", "tier": "Full Programme", "sort": 5, "sphere": "nations",
        "name": "The Complete Transformation Journey",
        "tagline": "Four weeks. Four tiers. One organisation, transformed end to end.",
        "focus": "All four tiers, from personal excellence through enterprise-wide change, delivered as one integrated programme.",
        "audience": "Organisations, agencies and public institutions committed to end-to-end change",
        "max_participants": None, "format": "Blended: workshops, retreats and virtual sessions", "duration": "4 weeks · All tiers",
        "outcomes": [
            "Every level of the organisation moving in one direction",
            "Personal, team, executive and enterprise change in sequence",
            "A transformation scorecard for the board",
            "Capacity that outlasts the programme",
        ],
        "modules": ["Week 1 · Introduction to Transformation", "Week 2 · Leadership Pipeline",
                    "Week 3 · Executive Transformation", "Week 4 · Enterprise-Wide Transformation"],
        "special": "Includes The Legacy Masterclass with TriNova's President",
    },
]

COHORTS = [
    # programme, title, start, end, mode, location, capacity
    ("introduction-to-transformation", "January Virtual Cohort", "2027-01-18", "2027-01-22", "Virtual", "Online (Zoom)", 50),
    ("introduction-to-transformation", "February Lagos Cohort", "2027-02-15", "2027-02-19", "In-person", "Lagos, Nigeria", 50),
    ("leadership-pipeline", "January Intensive", "2027-01-27", "2027-01-28", "In-person", "Lagos, Nigeria", 30),
    ("leadership-pipeline", "March Virtual Intensive", "2027-03-10", "2027-03-11", "Virtual", "Online (Zoom)", 30),
    ("executive-transformation", "Q1 Executive Retreat", "2027-02-24", "2027-02-26", "In-person", "Abuja, Nigeria", 15),
    ("executive-transformation", "Q2 Executive Retreat", "2027-05-12", "2027-05-14", "In-person", "Lagos, Nigeria", 15),
    ("enterprise-transformation", "Q1 Enterprise Retreat", "2027-03-17", "2027-03-19", "Hybrid", "Lagos, Nigeria + online", 120),
    ("complete-transformation-journey", "Spring Journey", "2027-04-05", "2027-04-30", "Hybrid", "Lagos, Nigeria + online", 60),
]


def seed(con):
    for p in PROGRAMMES:
        con.execute(
            """INSERT INTO programmes(slug,tier,name,sphere,tagline,focus,audience,max_participants,format,
                                      duration,outcomes,modules,special,sort)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(slug) DO UPDATE SET tier=excluded.tier,name=excluded.name,sphere=excluded.sphere,
                 tagline=excluded.tagline,focus=excluded.focus,audience=excluded.audience,
                 max_participants=excluded.max_participants,format=excluded.format,duration=excluded.duration,
                 outcomes=excluded.outcomes,modules=excluded.modules,special=excluded.special,sort=excluded.sort""",
            (p["slug"], p["tier"], p["name"], p["sphere"], p["tagline"], p["focus"], p["audience"],
             p["max_participants"], p["format"], p["duration"], json.dumps(p["outcomes"]),
             json.dumps(p["modules"]), p["special"], p["sort"]))
    if con.execute("SELECT COUNT(*) FROM cohorts").fetchone()[0] == 0:
        for c in COHORTS:
            con.execute("""INSERT INTO cohorts(programme_slug,title,start_date,end_date,mode,location,capacity,created_at)
                           VALUES(?,?,?,?,?,?,?,?)""", c + (time.time(),))
