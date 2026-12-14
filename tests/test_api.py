import os
import tempfile

os.environ["TRINOVA_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
os.environ["TRINOVA_ADMIN_EMAIL"] = "admin@test.local"
os.environ["TRINOVA_ADMIN_PASSWORD"] = "adminpass123"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

SIGNUP = {
    "company": {"name": "Acme Bank", "country": "Nigeria", "industry": "Banking"},
    "contact": {"name": "Ada Obi", "email": "ada@acme.com", "phone": "0800", "password": "secret123"},
}


def client():
    return TestClient(app)


def test_pages_and_catalogue():
    with client() as c:
        for p in ["/", "/programmes", "/programmes/leadership-pipeline", "/register", "/login", "/portal", "/admin",
                  "/about", "/contact", "/insights/human-capital", "/css/site.css", "/js/site.js"]:
            assert c.get(p).status_code == 200, p
        r = c.get("/programmes/leadership-pipeline")
        assert "<title>Leadership Pipeline |" in r.text
        assert c.get("/nope").status_code == 404
        progs = c.get("/api/programmes").json()
        assert len(progs) == 5
        assert all("price" not in str(p).lower() for p in progs)
        d = c.get("/api/programmes/executive-transformation").json()
        assert d["max_participants"] == 15 and d["cohorts"]


def test_signup_register_participants_cancel():
    with client() as c:
        prog = c.get("/api/programmes/leadership-pipeline").json()
        cohort = prog["cohorts"][0]
        body = dict(SIGNUP, registration={"programme_slug": "leadership-pipeline", "cohort_id": cohort["id"], "participants_count": 3})
        r = c.post("/api/auth/signup", json=body)
        assert r.status_code == 200, r.text
        reg = r.json()["registration"]
        assert reg["ref"].startswith("TN-")
        # duplicate email
        assert c.post("/api/auth/signup", json=SIGNUP).status_code == 409
        # seats consumed
        after = c.get("/api/programmes/leadership-pipeline").json()["cohorts"][0]
        assert after["seats_left"] == cohort["seats_left"] - 3
        # participants: too many rejected
        too_many = [{"name": "P%d" % i} for i in range(4)]
        assert c.put("/api/registrations/%d/participants" % reg["id"], json={"participants": too_many}).status_code == 400
        ok = c.put("/api/registrations/%d/participants" % reg["id"],
                   json={"participants": [{"name": "Bola", "email": "bola@acme.com"}, {"name": "Chi"}]})
        assert ok.status_code == 200 and len(ok.json()["participants"]) == 2
        # custom-date registration, over programme cap rejected
        assert c.post("/api/registrations", json={"programme_slug": "executive-transformation", "participants_count": 20}).status_code == 400
        r2 = c.post("/api/registrations", json={"programme_slug": "enterprise-transformation", "participants_count": 200, "preferred_mode": "Hybrid"})
        assert r2.status_code == 200
        regs = c.get("/api/registrations").json()
        assert len(regs) == 2
        assert c.post("/api/registrations/%d/cancel" % reg["id"]).status_code == 200
        assert c.post("/api/registrations/%d/cancel" % reg["id"]).status_code == 409
        restored = c.get("/api/programmes/leadership-pipeline").json()["cohorts"][0]
        assert restored["seats_left"] == cohort["seats_left"]
        # company cannot reach admin
        assert c.get("/api/admin/stats").status_code == 401


def test_capacity_and_isolation():
    with client() as c:
        prog = c.get("/api/programmes/executive-transformation").json()
        cohort = prog["cohorts"][0]
        body = {"company": {"name": "Beta Ltd", "country": "Ghana"},
                "contact": {"name": "Kofi Mensah", "email": "kofi@beta.com", "password": "secret123"},
                "registration": {"programme_slug": "executive-transformation", "cohort_id": cohort["id"], "participants_count": cohort["seats_left"]}}
        assert c.post("/api/auth/signup", json=body).status_code == 200
        full = c.post("/api/registrations", json={"programme_slug": "executive-transformation", "cohort_id": cohort["id"], "participants_count": 1})
        assert full.status_code == 409 and "seat" in full.json()["error"]
        # another company cannot see or edit Beta's registrations
        c.post("/api/auth/logout")
        c.post("/api/auth/login", json={"email": "ada@acme.com", "password": "secret123"})
        theirs = [r for r in c.get("/api/registrations").json() if r["programme_slug"] == "executive-transformation"]
        assert not theirs


def test_validation_messages():
    with client() as c:
        bad = {"company": {"name": "X"}, "contact": {"name": "Al", "email": "nope", "password": "short"}}
        r = c.post("/api/auth/signup", json=bad)
        assert r.status_code == 422 and r.json()["error"]


def test_admin_flow_and_exports():
    with client() as c:
        assert c.post("/api/auth/login", json={"email": "admin@test.local", "password": "wrong"}).status_code == 401
        assert c.post("/api/auth/login", json={"email": "admin@test.local", "password": "adminpass123"}).json()["role"] == "admin"
        stats = c.get("/api/admin/stats").json()
        assert stats["companies"] >= 1
        regs = c.get("/api/admin/registrations?status=submitted").json()
        rid = regs[0]["id"]
        assert c.patch("/api/admin/registrations/%d" % rid, json={"status": "confirmed", "admin_note": "Venue: Eko Hotel"}).status_code == 200
        assert c.get("/api/admin/registrations/%d" % rid).json()["status"] == "confirmed"
        assert c.patch("/api/admin/registrations/%d" % rid, json={"status": "bogus"}).status_code == 400
        new = c.post("/api/admin/cohorts", json={"programme_slug": "leadership-pipeline", "title": "June", "start_date": "2027-06-01",
                                                  "end_date": "2027-06-02", "mode": "Virtual", "capacity": 25})
        assert new.status_code == 200
        assert c.delete("/api/admin/cohorts/%d" % new.json()["id"]).status_code == 200
        csv = c.get("/api/admin/export/registrations.csv")
        assert csv.status_code == 200 and "Reference" in csv.text
        assert c.get("/api/admin/export/participants.csv").status_code == 200
        cos = c.get("/api/admin/companies").json()
        pw = c.post("/api/admin/companies/%d/reset-password" % cos[0]["id"]).json()
        assert len(pw["temporary_password"]) >= 8


def test_enquiry_and_honeypot():
    with client() as c:
        assert c.post("/api/enquiries", json={"name": "Tolu", "email": "tolu@x.com", "message": "Hello there"}).status_code == 200
        assert c.post("/api/enquiries", json={"name": "Bot", "email": "b@x.com", "website": "spam"}).status_code == 200
        c.post("/api/auth/login", json={"email": "admin@test.local", "password": "adminpass123"})
        names = [e["name"] for e in c.get("/api/admin/enquiries").json()]
        assert "Tolu" in names and "Bot" not in names


def test_new_pages_proposals_and_kingschat():
    with client() as c:
        for p in ["/who-we-serve", "/engagements"]:
            r = c.get(p)
            assert r.status_code == 200 and "TriNova" in r.text, p
        prop = {"kind": "proposal", "name": "Tunde Ade", "organization": "Ministry of Works", "email": "tunde@gov.ng",
                "country": "Nigeria", "sector": "Government and the public sector", "org_size": "1,000–4,999",
                "timeline": "3–6 months", "interest": "Sector-wide transformation", "message": "Reform programme",
                "kingschat": "@tunde"}
        assert c.post("/api/enquiries", json=prop).status_code == 200
        assert c.post("/api/enquiries", json=dict(prop, kind="spam")).status_code == 422
        body = {"company": {"name": "KC Org", "country": "Ghana"},
                "contact": {"name": "Kofi Mensah", "email": "kofi@kc.org", "phone": "0200", "password": "secret123", "kingschat": "@kofi"}}
        assert c.post("/api/auth/signup", json=body).status_code == 200
        assert c.get("/api/me").json()["user"]["kingschat"] == "@kofi"
        c.post("/api/auth/logout")
        assert c.post("/api/auth/login", json={"email": "admin@test.local", "password": "adminpass123"}).status_code == 200
        enq = [q for q in c.get("/api/admin/enquiries").json() if q["email"] == "tunde@gov.ng"][0]
        assert enq["kind"] == "proposal" and enq["kingschat"] == "@tunde" and enq["sector"].startswith("Government")
        co = [x for x in c.get("/api/admin/companies").json() if x["name"] == "KC Org"][0]
        assert co["contact_kingschat"] == "@kofi"


def test_brochure_request_and_public_programmes_hide_detail(monkeypatch):
    monkeypatch.setenv("TRINOVA_BROCHURE_URL", "https://example.org/trinova.pdf")
    with client() as c:
        assert c.get("/brochure").status_code == 200
        r = c.post("/api/enquiries", json={"kind": "brochure", "name": "Ama Owusu", "organization": "Bank X",
                                           "email": "ama@bankx.com", "message": "Brochure request"})
        assert r.json()["brochure_url"] == "https://example.org/trinova.pdf"
        progs = c.get("/api/programmes").json()
        assert progs and all("modules" not in p and "outcomes" not in p and "special" not in p for p in progs)
        one = c.get("/api/programmes/executive-transformation").json()
        assert "modules" not in one and "special" not in one
        assert c.post("/api/auth/login", json={"email": "admin@test.local", "password": "adminpass123"}).status_code == 200
        assert [q for q in c.get("/api/admin/enquiries").json() if q["email"] == "ama@bankx.com"][0]["kind"] == "brochure"
