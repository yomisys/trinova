"""TriNova Institute: public site, company registration portal and admin API."""
import csv
import hashlib
import html
import io
import json
import os
import re
import secrets
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import date
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

from . import db, mailer

WEB = os.path.join(db.ROOT, "web")
COOKIE = "tn_session"
SECURE_COOKIE = os.environ.get("TRINOVA_SECURE_COOKIE", "0") == "1"
SESSION_DAYS = 30
STATUSES = ("submitted", "confirmed", "completed", "cancelled")
ACTIVE = ("submitted", "confirmed")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SITE_URL = os.environ.get("SITE_URL", "http://localhost:8900")  # production: https://www.trinovainstitute.com


# ---------- helpers ----------

def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    return hashlib.pbkdf2_hmac("sha256", pw.encode(), salt.encode(), 200_000).hex(), salt


def check_pw(pw, pw_hash, salt):
    return secrets.compare_digest(hash_pw(pw, salt)[0], pw_hash)


def bootstrap_admin():
    con = db.connect()
    try:
        if con.execute("SELECT 1 FROM users WHERE role='admin'").fetchone():
            return
        email = os.environ.get("TRINOVA_ADMIN_EMAIL", "admin@trinova.local").lower()
        pw = os.environ.get("TRINOVA_ADMIN_PASSWORD") or secrets.token_urlsafe(12)
        h, s = hash_pw(pw)
        con.execute("INSERT INTO users(email,name,pw_hash,salt,role,created_at) VALUES(?,?,?,?, 'admin', ?)",
                    (email, "Administrator", h, s, db.now()))
        con.commit()
        if not os.environ.get("TRINOVA_ADMIN_PASSWORD"):
            path = os.path.join(db.ROOT, "admin_credentials.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write("TriNova admin login\nURL: %s/admin\nEmail: %s\nPassword: %s\n" % (SITE_URL, email, pw))
            print("[trinova] admin account created; credentials written to %s" % path)
    finally:
        con.close()


@asynccontextmanager
async def lifespan(app):
    db.init()
    bootstrap_admin()
    yield


app = FastAPI(title="TriNova", lifespan=lifespan, docs_url=None, redoc_url=None)


def get_db():
    con = db.connect()
    try:
        yield con
    finally:
        con.close()


_hits = defaultdict(deque)


def rate_limit(request: Request, bucket: str, limit=20, window=600):
    ip = request.client.host if request.client else "?"
    q = _hits[(bucket, ip)]
    t = time.time()
    while q and q[0] < t - window:
        q.popleft()
    if len(q) >= limit:
        raise HTTPException(429, "Too many attempts. Please wait a few minutes and try again.")
    q.append(t)


def current_user(request: Request, con=Depends(get_db)):
    tok = request.cookies.get(COOKIE)
    if not tok:
        return None
    row = con.execute(
        """SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id
           WHERE s.token=? AND s.created_at>?""", (tok, time.time() - SESSION_DAYS * 86400)).fetchone()
    return row


def need_company(user=Depends(current_user)):
    if not user or user["role"] != "company":
        raise HTTPException(401, "Please sign in to your organisation account.")
    return user


def need_admin(user=Depends(current_user)):
    if not user or user["role"] != "admin":
        raise HTTPException(401, "Admin sign-in required.")
    return user


def start_session(con, resp, user_id):
    tok = secrets.token_urlsafe(32)
    con.execute("INSERT INTO sessions(token,user_id,created_at) VALUES(?,?,?)", (tok, user_id, db.now()))
    con.commit()
    resp.set_cookie(COOKIE, tok, max_age=SESSION_DAYS * 86400, httponly=True, samesite="lax", secure=SECURE_COOKIE)


def programme_dict(r):
    # Modules, outcomes and the Legacy Masterclass line live in the brochure, not the public site.
    d = dict(r)
    for k in ("outcomes", "modules", "special"):
        d.pop(k, None)
    return d


def seats_taken(con, cohort_id, exclude_reg=None):
    q = "SELECT COALESCE(SUM(participants_count),0) FROM registrations WHERE cohort_id=? AND status IN ('submitted','confirmed','completed')"
    args = [cohort_id]
    if exclude_reg:
        q += " AND id<>?"
        args.append(exclude_reg)
    return con.execute(q, args).fetchone()[0]


def cohort_dict(con, r):
    d = dict(r)
    d["seats_taken"] = seats_taken(con, r["id"])
    d["seats_left"] = max(0, r["capacity"] - d["seats_taken"])
    d["bookable"] = r["status"] == "open" and r["start_date"] >= date.today().isoformat() and d["seats_left"] > 0
    return d


def reg_dict(con, r, with_participants=True):
    d = dict(r)
    p = con.execute("SELECT name,tier FROM programmes WHERE slug=?", (r["programme_slug"],)).fetchone()
    d["programme_name"] = p["name"] if p else r["programme_slug"]
    d["programme_tier"] = p["tier"] if p else ""
    c = con.execute("SELECT * FROM cohorts WHERE id=?", (r["cohort_id"],)).fetchone() if r["cohort_id"] else None
    d["cohort"] = dict(c) if c else None
    if with_participants:
        d["participants"] = [dict(x) for x in con.execute(
            "SELECT id,name,email,job_title FROM participants WHERE registration_id=? ORDER BY id", (r["id"],))]
    else:
        d["participants_named"] = con.execute(
            "SELECT COUNT(*) FROM participants WHERE registration_id=?", (r["id"],)).fetchone()[0]
    return d


def clean(s, n=500):
    return (s or "").strip()[:n]


# ---------- models ----------

class CompanyIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    industry: str = Field("", max_length=100)
    size: str = Field("", max_length=40)
    country: str = Field("", max_length=80)
    city: str = Field("", max_length=80)
    address: str = Field("", max_length=300)
    website: str = Field("", max_length=200)


class ContactIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(max_length=160)
    phone: str = Field("", max_length=40)
    job_title: str = Field("", max_length=100)
    kingschat: str = Field("", max_length=60)
    password: str = Field(min_length=8, max_length=200)

    @field_validator("email")
    @classmethod
    def _email(cls, v):
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("Enter a valid email address.")
        return v


class RegistrationIn(BaseModel):
    programme_slug: str
    cohort_id: Optional[int] = None
    preferred_mode: str = Field("", max_length=40)
    preferred_start: str = Field("", max_length=40)
    participants_count: int = Field(ge=1, le=5000)
    objectives: str = Field("", max_length=3000)


class SignupIn(BaseModel):
    company: CompanyIn
    contact: ContactIn
    registration: Optional[RegistrationIn] = None


class LoginIn(BaseModel):
    email: str
    password: str


class ParticipantIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field("", max_length=160)
    job_title: str = Field("", max_length=100)


class ParticipantsIn(BaseModel):
    participants: List[ParticipantIn]


class ProfileIn(BaseModel):
    company: CompanyIn
    name: str = Field(min_length=2, max_length=120)
    phone: str = Field("", max_length=40)
    job_title: str = Field("", max_length=100)
    kingschat: str = Field("", max_length=60)


class PasswordIn(BaseModel):
    current: str
    new: str = Field(min_length=8, max_length=200)


class EnquiryIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    organization: str = Field("", max_length=160)
    email: str = Field(max_length=160)
    phone: str = Field("", max_length=40)
    interest: str = Field("", max_length=120)
    message: str = Field("", max_length=4000)
    kind: str = Field("enquiry", pattern="^(enquiry|proposal|brochure)$")
    kingschat: str = Field("", max_length=60)
    country: str = Field("", max_length=80)
    sector: str = Field("", max_length=80)
    org_size: str = Field("", max_length=40)
    timeline: str = Field("", max_length=60)
    website: str = ""  # honeypot

    @field_validator("email")
    @classmethod
    def _email(cls, v):
        v = v.strip().lower()
        if not EMAIL_RE.match(v):
            raise ValueError("Enter a valid email address.")
        return v


class AdminRegUpdate(BaseModel):
    status: Optional[str] = None
    admin_note: Optional[str] = Field(None, max_length=3000)
    cohort_id: Optional[int] = None
    clear_cohort: bool = False


class CohortIn(BaseModel):
    programme_slug: str
    title: str = Field("", max_length=120)
    start_date: str
    end_date: str
    mode: str = Field(max_length=40)
    location: str = Field("", max_length=160)
    capacity: int = Field(ge=1, le=100000)
    status: str = "open"

    @field_validator("start_date", "end_date")
    @classmethod
    def _date(cls, v):
        try:
            date.fromisoformat(v)
        except ValueError:
            raise ValueError("Use YYYY-MM-DD dates.")
        return v


# ---------- error shape ----------

@app.exception_handler(HTTPException)
async def http_err(request, exc):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)


from fastapi.exceptions import RequestValidationError  # noqa: E402


@app.exception_handler(RequestValidationError)
async def validation_err(request, exc):
    first = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(x) for x in first.get("loc", [])[1:])
    msg = first.get("msg", "Invalid input").replace("Value error, ", "")
    return JSONResponse({"error": msg, "field": field}, status_code=422)


# ---------- public API ----------

@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/programmes")
def programmes(con=Depends(get_db)):
    out = []
    for r in con.execute("SELECT * FROM programmes ORDER BY sort"):
        d = programme_dict(r)
        d["next_cohorts"] = [cohort_dict(con, c) for c in con.execute(
            "SELECT * FROM cohorts WHERE programme_slug=? AND status='open' AND start_date>=? ORDER BY start_date LIMIT 2",
            (r["slug"], date.today().isoformat()))]
        out.append(d)
    return out


@app.get("/api/programmes/{slug}")
def programme(slug: str, con=Depends(get_db)):
    r = con.execute("SELECT * FROM programmes WHERE slug=?", (slug,)).fetchone()
    if not r:
        raise HTTPException(404, "Programme not found")
    d = programme_dict(r)
    d["cohorts"] = [cohort_dict(con, c) for c in con.execute(
        "SELECT * FROM cohorts WHERE programme_slug=? AND status<>'cancelled' AND start_date>=? ORDER BY start_date",
        (slug, date.today().isoformat()))]
    return d


@app.post("/api/enquiries")
def enquiry(body: EnquiryIn, request: Request, con=Depends(get_db)):
    rate_limit(request, "enquiry", limit=10)
    if body.website:  # bot filled the hidden field
        return {"ok": True}
    con.execute("""INSERT INTO enquiries(name,organization,email,phone,interest,message,kind,kingschat,
                                         country,sector,org_size,timeline,created_at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (clean(body.name), clean(body.organization), body.email, clean(body.phone),
                 clean(body.interest), clean(body.message, 4000), body.kind, clean(body.kingschat),
                 clean(body.country), clean(body.sector), clean(body.org_size), clean(body.timeline), db.now()))
    con.commit()
    label = {"proposal": "proposal request", "brochure": "brochure request"}.get(body.kind, "enquiry")
    details = "\n".join("%s: %s" % (k, v) for k, v in (
        ("KingsChat", body.kingschat), ("Country", body.country), ("Sector", body.sector),
        ("People involved", body.org_size), ("Start", body.timeline)) if v)
    mailer.send(mailer.admin_address(), "New %s from %s" % (label, body.name),
                "%s (%s)\n%s %s\nInterest: %s\n%s\n\n%s" % (body.name, body.organization, body.email, body.phone,
                                                            body.interest, details, body.message))
    if body.kind == "brochure":
        return {"ok": True, "brochure_url": brochure_url()}
    return {"ok": True}


def brochure_url():
    """TRINOVA_BROCHURE_URL (e.g. a shared Drive link) wins; else a PDF dropped into web/assets."""
    url = os.environ.get("TRINOVA_BROCHURE_URL", "").strip()
    if url:
        return url
    if os.path.exists(os.path.join(WEB, "assets", "trinova-brochure.pdf")):
        return "/assets/trinova-brochure.pdf"
    return ""


# ---------- auth ----------

@app.post("/api/auth/signup")
def signup(body: SignupIn, request: Request, response: Response, con=Depends(get_db)):
    rate_limit(request, "signup", limit=10)
    if con.execute("SELECT 1 FROM users WHERE email=?", (body.contact.email,)).fetchone():
        raise HTTPException(409, "An account with this email already exists. Sign in instead.")
    if body.registration:
        validate_registration(con, body.registration)
    c = body.company
    cur = con.execute("""INSERT INTO companies(name,industry,size,country,city,address,website,created_at)
                         VALUES(?,?,?,?,?,?,?,?)""",
                      (clean(c.name), clean(c.industry), clean(c.size), clean(c.country), clean(c.city),
                       clean(c.address), clean(c.website), db.now()))
    company_id = cur.lastrowid
    h, s = hash_pw(body.contact.password)
    cur = con.execute("""INSERT INTO users(company_id,email,name,phone,job_title,kingschat,pw_hash,salt,role,created_at)
                         VALUES(?,?,?,?,?,?,?,?, 'company', ?)""",
                      (company_id, body.contact.email, clean(body.contact.name), clean(body.contact.phone),
                       clean(body.contact.job_title), clean(body.contact.kingschat), h, s, db.now()))
    user_id = cur.lastrowid
    reg = None
    if body.registration:
        reg = create_registration(con, company_id, user_id, body.registration)
    con.commit()
    start_session(con, response, user_id)
    mailer.send(body.contact.email, "Welcome to TriNova",
                "Hello %s,\n\nYour organisation account for %s is ready. Sign in at %s/login to manage "
                "registrations and participants.\n\nTriNova Institute" %
                (body.contact.name, c.name, SITE_URL))
    return {"ok": True, "registration": reg}


@app.post("/api/auth/login")
def login(body: LoginIn, request: Request, response: Response, con=Depends(get_db)):
    rate_limit(request, "login")
    u = con.execute("SELECT * FROM users WHERE email=?", (body.email.strip().lower(),)).fetchone()
    if not u or not check_pw(body.password, u["pw_hash"], u["salt"]):
        raise HTTPException(401, "Email or password is incorrect.")
    start_session(con, response, u["id"])
    return {"ok": True, "role": u["role"]}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response, con=Depends(get_db)):
    tok = request.cookies.get(COOKIE)
    if tok:
        con.execute("DELETE FROM sessions WHERE token=?", (tok,))
        con.commit()
    response.delete_cookie(COOKIE)
    return {"ok": True}


@app.get("/api/me")
def me(user=Depends(current_user), con=Depends(get_db)):
    if not user:
        return {"user": None}
    u = {k: user[k] for k in ("id", "email", "name", "phone", "job_title", "kingschat", "role")}
    comp = None
    if user["company_id"]:
        comp = dict(con.execute("SELECT * FROM companies WHERE id=?", (user["company_id"],)).fetchone())
    return {"user": u, "company": comp}


@app.put("/api/me")
def update_me(body: ProfileIn, user=Depends(need_company), con=Depends(get_db)):
    c = body.company
    con.execute("""UPDATE companies SET name=?,industry=?,size=?,country=?,city=?,address=?,website=? WHERE id=?""",
                (clean(c.name), clean(c.industry), clean(c.size), clean(c.country), clean(c.city),
                 clean(c.address), clean(c.website), user["company_id"]))
    con.execute("UPDATE users SET name=?,phone=?,job_title=?,kingschat=? WHERE id=?",
                (clean(body.name), clean(body.phone), clean(body.job_title), clean(body.kingschat), user["id"]))
    con.commit()
    return {"ok": True}


@app.post("/api/me/password")
def change_password(body: PasswordIn, request: Request, user=Depends(current_user), con=Depends(get_db)):
    if not user:
        raise HTTPException(401, "Please sign in.")
    rate_limit(request, "password")
    if not check_pw(body.current, user["pw_hash"], user["salt"]):
        raise HTTPException(400, "Current password is incorrect.")
    h, s = hash_pw(body.new)
    con.execute("UPDATE users SET pw_hash=?, salt=? WHERE id=?", (h, s, user["id"]))
    con.execute("DELETE FROM sessions WHERE user_id=? AND token<>?", (user["id"], request.cookies.get(COOKIE)))
    con.commit()
    return {"ok": True}


# ---------- company registrations ----------

def validate_registration(con, r: RegistrationIn, exclude_reg=None):
    p = con.execute("SELECT * FROM programmes WHERE slug=?", (r.programme_slug,)).fetchone()
    if not p:
        raise HTTPException(400, "Choose a programme.")
    if p["max_participants"] and r.participants_count > p["max_participants"]:
        raise HTTPException(400, "%s takes up to %d participants per cohort. Register a second cohort for larger groups."
                            % (p["name"], p["max_participants"]))
    if r.cohort_id:
        c = con.execute("SELECT * FROM cohorts WHERE id=?", (r.cohort_id,)).fetchone()
        if not c or c["programme_slug"] != r.programme_slug:
            raise HTTPException(400, "That cohort does not belong to this programme.")
        if c["status"] != "open" or c["start_date"] < date.today().isoformat():
            raise HTTPException(409, "That cohort is no longer open for registration.")
        left = c["capacity"] - seats_taken(con, c["id"], exclude_reg)
        if r.participants_count > left:
            raise HTTPException(409, "Only %d seat%s left in that cohort. Reduce the number of participants or choose another date."
                                % (left, "" if left == 1 else "s"))
    return p


def create_registration(con, company_id, user_id, r: RegistrationIn):
    p = validate_registration(con, r)
    t = db.now()
    cur = con.execute("""INSERT INTO registrations(company_id,user_id,programme_slug,cohort_id,preferred_mode,
                           preferred_start,participants_count,objectives,status,created_at,updated_at)
                         VALUES(?,?,?,?,?,?,?,?, 'submitted', ?, ?)""",
                      (company_id, user_id, r.programme_slug, r.cohort_id, clean(r.preferred_mode),
                       clean(r.preferred_start), r.participants_count, clean(r.objectives, 3000), t, t))
    rid = cur.lastrowid
    ref = "TN-%s-%04d" % (time.strftime("%Y"), rid)
    con.execute("UPDATE registrations SET ref=? WHERE id=?", (ref, rid))
    comp = con.execute("SELECT name FROM companies WHERE id=?", (company_id,)).fetchone()
    u = con.execute("SELECT name,email FROM users WHERE id=?", (user_id,)).fetchone()
    when = ""
    if r.cohort_id:
        c = con.execute("SELECT * FROM cohorts WHERE id=?", (r.cohort_id,)).fetchone()
        when = "%s, %s to %s (%s, %s)" % (c["title"], c["start_date"], c["end_date"], c["mode"], c["location"])
    else:
        when = "Dates to be agreed (preferred: %s, %s)" % (r.preferred_start or "flexible", r.preferred_mode or "any format")
    summary = "Reference: %s\nProgramme: %s\nSchedule: %s\nParticipants: %d" % (ref, p["name"], when, r.participants_count)
    mailer.send(u["email"], "Registration received: %s (%s)" % (p["name"], ref),
                "Hello %s,\n\nThank you for registering %s.\n\n%s\n\nOur team will confirm your place shortly. "
                "Add participant names any time at %s/portal.\n\nTriNova Institute"
                % (u["name"], comp["name"], summary, SITE_URL))
    mailer.send(mailer.admin_address(), "New registration %s from %s" % (ref, comp["name"]),
                "%s\nContact: %s <%s>\n\nObjectives:\n%s" % (summary, u["name"], u["email"], r.objectives))
    return {"id": rid, "ref": ref}


@app.get("/api/registrations")
def my_registrations(user=Depends(need_company), con=Depends(get_db)):
    rows = con.execute("SELECT * FROM registrations WHERE company_id=? ORDER BY created_at DESC", (user["company_id"],))
    return [reg_dict(con, r) for r in rows.fetchall()]


@app.post("/api/registrations")
def new_registration(body: RegistrationIn, request: Request, user=Depends(need_company), con=Depends(get_db)):
    rate_limit(request, "register", limit=30)
    reg = create_registration(con, user["company_id"], user["id"], body)
    con.commit()
    return reg


def own_reg(con, user, rid):
    r = con.execute("SELECT * FROM registrations WHERE id=? AND company_id=?", (rid, user["company_id"])).fetchone()
    if not r:
        raise HTTPException(404, "Registration not found")
    return r


@app.put("/api/registrations/{rid}/participants")
def set_participants(rid: int, body: ParticipantsIn, user=Depends(need_company), con=Depends(get_db)):
    r = own_reg(con, user, rid)
    if r["status"] not in ACTIVE:
        raise HTTPException(409, "This registration can no longer be edited.")
    people = [p for p in body.participants if p.name.strip()]
    if len(people) > r["participants_count"]:
        raise HTTPException(400, "You registered %d participant%s. Contact us to add more seats."
                            % (r["participants_count"], "" if r["participants_count"] == 1 else "s"))
    for p in people:
        if p.email and not EMAIL_RE.match(p.email.strip()):
            raise HTTPException(400, "Check the email for %s." % p.name)
    con.execute("DELETE FROM participants WHERE registration_id=?", (rid,))
    for p in people:
        con.execute("INSERT INTO participants(registration_id,name,email,job_title) VALUES(?,?,?,?)",
                    (rid, clean(p.name, 120), clean(p.email, 160).lower(), clean(p.job_title, 100)))
    con.execute("UPDATE registrations SET updated_at=? WHERE id=?", (db.now(), rid))
    con.commit()
    return reg_dict(con, own_reg(con, user, rid))


@app.post("/api/registrations/{rid}/cancel")
def cancel_registration(rid: int, user=Depends(need_company), con=Depends(get_db)):
    r = own_reg(con, user, rid)
    if r["status"] not in ACTIVE:
        raise HTTPException(409, "This registration can no longer be cancelled.")
    con.execute("UPDATE registrations SET status='cancelled', updated_at=? WHERE id=?", (db.now(), rid))
    con.commit()
    mailer.send(mailer.admin_address(), "Registration %s cancelled by company" % r["ref"], "Cancelled from the portal.")
    return {"ok": True}


# ---------- admin ----------

@app.get("/api/admin/stats")
def admin_stats(user=Depends(need_admin), con=Depends(get_db)):
    by_status = {s: 0 for s in STATUSES}
    for r in con.execute("SELECT status, COUNT(*) n FROM registrations GROUP BY status"):
        by_status[r["status"]] = r["n"]
    seats = con.execute("SELECT COALESCE(SUM(participants_count),0) FROM registrations WHERE status IN ('submitted','confirmed')").fetchone()[0]
    upcoming = [cohort_dict(con, c) for c in con.execute(
        "SELECT c.*, p.name programme_name FROM cohorts c JOIN programmes p ON p.slug=c.programme_slug "
        "WHERE c.start_date>=? AND c.status<>'cancelled' ORDER BY c.start_date LIMIT 6", (date.today().isoformat(),))]
    return {
        "companies": con.execute("SELECT COUNT(*) FROM companies").fetchone()[0],
        "registrations": by_status,
        "seats_booked": seats,
        "open_enquiries": con.execute("SELECT COUNT(*) FROM enquiries WHERE handled=0").fetchone()[0],
        "upcoming": upcoming,
    }


def admin_reg_rows(con, status=None, programme=None, q=None):
    sql = """SELECT r.*, co.name company_name, u.name contact_name, u.email contact_email, u.phone contact_phone, u.kingschat contact_kingschat
             FROM registrations r JOIN companies co ON co.id=r.company_id LEFT JOIN users u ON u.id=r.user_id WHERE 1=1"""
    args = []
    if status:
        sql += " AND r.status=?"
        args.append(status)
    if programme:
        sql += " AND r.programme_slug=?"
        args.append(programme)
    if q:
        sql += " AND (co.name LIKE ? OR r.ref LIKE ? OR u.email LIKE ? OR u.name LIKE ?)"
        args += ["%" + q + "%"] * 4
    return con.execute(sql + " ORDER BY r.created_at DESC", args).fetchall()


@app.get("/api/admin/registrations")
def admin_registrations(status: str = "", programme: str = "", q: str = "",
                        user=Depends(need_admin), con=Depends(get_db)):
    return [reg_dict(con, r, with_participants=False) for r in admin_reg_rows(con, status, programme, q)]


@app.get("/api/admin/registrations/{rid}")
def admin_registration(rid: int, user=Depends(need_admin), con=Depends(get_db)):
    rows = [r for r in admin_reg_rows(con) if r["id"] == rid]
    if not rows:
        raise HTTPException(404, "Registration not found")
    d = reg_dict(con, rows[0])
    d["company"] = dict(con.execute("SELECT * FROM companies WHERE id=?", (rows[0]["company_id"],)).fetchone())
    return d


@app.patch("/api/admin/registrations/{rid}")
def admin_update_registration(rid: int, body: AdminRegUpdate, user=Depends(need_admin), con=Depends(get_db)):
    r = con.execute("SELECT * FROM registrations WHERE id=?", (rid,)).fetchone()
    if not r:
        raise HTTPException(404, "Registration not found")
    sets, args = [], []
    if body.status is not None:
        if body.status not in STATUSES:
            raise HTTPException(400, "Unknown status")
        sets.append("status=?")
        args.append(body.status)
    if body.admin_note is not None:
        sets.append("admin_note=?")
        args.append(body.admin_note.strip())
    if body.clear_cohort:
        sets.append("cohort_id=NULL")
    elif body.cohort_id is not None:
        c = con.execute("SELECT * FROM cohorts WHERE id=?", (body.cohort_id,)).fetchone()
        if not c or c["programme_slug"] != r["programme_slug"]:
            raise HTTPException(400, "That cohort is for a different programme.")
        left = c["capacity"] - seats_taken(con, c["id"], exclude_reg=rid)
        if r["participants_count"] > left:
            raise HTTPException(409, "That cohort has only %d seats left." % left)
        sets.append("cohort_id=?")
        args.append(body.cohort_id)
    if not sets:
        return {"ok": True}
    con.execute("UPDATE registrations SET %s, updated_at=? WHERE id=?" % ", ".join(sets), args + [db.now(), rid])
    con.commit()
    if body.status and body.status != r["status"] and body.status in ("confirmed", "cancelled"):
        u = con.execute("SELECT name,email FROM users WHERE id=?", (r["user_id"],)).fetchone()
        if u:
            mailer.send(u["email"], "Registration %s %s" % (r["ref"], body.status),
                        "Hello %s,\n\nYour registration %s is now %s.%s\n\nView it at %s/portal\n\nTriNova Institute"
                        % (u["name"], r["ref"], body.status,
                           ("\n\nNote from our team: " + body.admin_note) if body.admin_note else "", SITE_URL))
    return {"ok": True}


@app.get("/api/admin/companies")
def admin_companies(user=Depends(need_admin), con=Depends(get_db)):
    rows = con.execute("""SELECT co.*, (SELECT COUNT(*) FROM registrations r WHERE r.company_id=co.id) regs,
                            (SELECT email FROM users u WHERE u.company_id=co.id ORDER BY id LIMIT 1) contact_email,
                            (SELECT name FROM users u WHERE u.company_id=co.id ORDER BY id LIMIT 1) contact_name,
                            (SELECT phone FROM users u WHERE u.company_id=co.id ORDER BY id LIMIT 1) contact_phone,
                            (SELECT kingschat FROM users u WHERE u.company_id=co.id ORDER BY id LIMIT 1) contact_kingschat
                          FROM companies co ORDER BY co.created_at DESC""")
    return [dict(r) for r in rows]


@app.post("/api/admin/companies/{cid}/reset-password")
def admin_reset_password(cid: int, user=Depends(need_admin), con=Depends(get_db)):
    u = con.execute("SELECT * FROM users WHERE company_id=? ORDER BY id LIMIT 1", (cid,)).fetchone()
    if not u:
        raise HTTPException(404, "No account for that company")
    pw = secrets.token_urlsafe(9)
    h, s = hash_pw(pw)
    con.execute("UPDATE users SET pw_hash=?, salt=? WHERE id=?", (h, s, u["id"]))
    con.execute("DELETE FROM sessions WHERE user_id=?", (u["id"],))
    con.commit()
    return {"email": u["email"], "temporary_password": pw}


@app.get("/api/admin/cohorts")
def admin_cohorts(user=Depends(need_admin), con=Depends(get_db)):
    rows = con.execute("""SELECT c.*, p.name programme_name FROM cohorts c JOIN programmes p ON p.slug=c.programme_slug
                          ORDER BY c.start_date DESC""").fetchall()
    return [cohort_dict(con, r) for r in rows]


def _check_cohort(con, body):
    if not con.execute("SELECT 1 FROM programmes WHERE slug=?", (body.programme_slug,)).fetchone():
        raise HTTPException(400, "Choose a programme.")
    if body.end_date < body.start_date:
        raise HTTPException(400, "End date is before start date.")
    if body.status not in ("open", "closed", "cancelled"):
        raise HTTPException(400, "Status must be open, closed or cancelled.")


@app.post("/api/admin/cohorts")
def admin_create_cohort(body: CohortIn, user=Depends(need_admin), con=Depends(get_db)):
    _check_cohort(con, body)
    cur = con.execute("""INSERT INTO cohorts(programme_slug,title,start_date,end_date,mode,location,capacity,status,created_at)
                         VALUES(?,?,?,?,?,?,?,?,?)""",
                      (body.programme_slug, clean(body.title, 120), body.start_date, body.end_date, clean(body.mode, 40),
                       clean(body.location, 160), body.capacity, body.status, db.now()))
    con.commit()
    return {"id": cur.lastrowid}


@app.put("/api/admin/cohorts/{cid}")
def admin_update_cohort(cid: int, body: CohortIn, user=Depends(need_admin), con=Depends(get_db)):
    _check_cohort(con, body)
    if not con.execute("SELECT 1 FROM cohorts WHERE id=?", (cid,)).fetchone():
        raise HTTPException(404, "Cohort not found")
    con.execute("""UPDATE cohorts SET programme_slug=?,title=?,start_date=?,end_date=?,mode=?,location=?,capacity=?,status=?
                   WHERE id=?""", (body.programme_slug, clean(body.title, 120), body.start_date, body.end_date,
                                   clean(body.mode, 40), clean(body.location, 160), body.capacity, body.status, cid))
    con.commit()
    return {"ok": True}


@app.delete("/api/admin/cohorts/{cid}")
def admin_delete_cohort(cid: int, user=Depends(need_admin), con=Depends(get_db)):
    n = con.execute("SELECT COUNT(*) FROM registrations WHERE cohort_id=? AND status<>'cancelled'", (cid,)).fetchone()[0]
    if n:
        raise HTTPException(409, "%d registration%s use this cohort. Close or cancel it instead." % (n, "" if n == 1 else "s"))
    con.execute("DELETE FROM cohorts WHERE id=?", (cid,))
    con.commit()
    return {"ok": True}


@app.get("/api/admin/enquiries")
def admin_enquiries(user=Depends(need_admin), con=Depends(get_db)):
    return [dict(r) for r in con.execute("SELECT * FROM enquiries ORDER BY handled, created_at DESC")]


@app.post("/api/admin/enquiries/{eid}/toggle")
def admin_toggle_enquiry(eid: int, user=Depends(need_admin), con=Depends(get_db)):
    con.execute("UPDATE enquiries SET handled=1-handled WHERE id=?", (eid,))
    con.commit()
    return {"ok": True}


def csv_response(name, header, rows):
    buf = io.StringIO()
    buf.write("﻿")  # Excel-friendly UTF-8
    w = csv.writer(buf)
    w.writerow(header)
    for row in rows:
        # neutralise spreadsheet formulas in user-supplied text
        w.writerow(["'" + v if isinstance(v, str) and v[:1] in "=+-@" else v for v in row])
    return Response(buf.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="%s"' % name})


def fmt_ts(t):
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(t))


@app.get("/api/admin/export/registrations.csv")
def export_registrations(user=Depends(need_admin), con=Depends(get_db)):
    rows = []
    for r in admin_reg_rows(con):
        d = reg_dict(con, r, with_participants=False)
        c = d["cohort"] or {}
        rows.append([r["ref"], fmt_ts(r["created_at"]), r["company_name"], r["contact_name"], r["contact_email"],
                     r["contact_phone"], d["programme_name"], c.get("title", ""), c.get("start_date", r["preferred_start"]),
                     c.get("mode", r["preferred_mode"]), c.get("location", ""), r["participants_count"],
                     d["participants_named"], r["status"], r["objectives"], r["admin_note"]])
    return csv_response("trinova-registrations.csv",
                        ["Reference", "Submitted", "Company", "Contact", "Email", "Phone", "Programme", "Cohort",
                         "Start / preferred", "Mode", "Location", "Seats", "Named participants", "Status",
                         "Objectives", "Admin note"], rows)


@app.get("/api/admin/export/participants.csv")
def export_participants(user=Depends(need_admin), con=Depends(get_db)):
    rows = con.execute("""SELECT r.ref, co.name company, p.name programme, c.title cohort, c.start_date,
                                 pa.name, pa.email, pa.job_title, r.status
                          FROM participants pa JOIN registrations r ON r.id=pa.registration_id
                          JOIN companies co ON co.id=r.company_id JOIN programmes p ON p.slug=r.programme_slug
                          LEFT JOIN cohorts c ON c.id=r.cohort_id ORDER BY r.created_at, pa.id""").fetchall()
    return csv_response("trinova-participants.csv",
                        ["Reference", "Company", "Programme", "Cohort", "Start", "Participant", "Email", "Job title", "Status"],
                        [list(r) for r in rows])


# ---------- pages ----------

def page(name):
    return FileResponse(os.path.join(WEB, name), headers={"Cache-Control": "no-cache"})


@app.get("/", include_in_schema=False)
def home():
    return page("index.html")


@app.get("/programmes", include_in_schema=False)
def programmes_page():
    return page("programmes.html")


@app.get("/programmes/{slug}", include_in_schema=False)
def programme_page(slug: str, con=Depends(get_db)):
    p = con.execute("SELECT name, tagline FROM programmes WHERE slug=?", (slug,)).fetchone()
    if not p:
        return not_found()
    with open(os.path.join(WEB, "programme.html"), encoding="utf-8") as f:
        doc = f.read()
    doc = doc.replace("{{title}}", html.escape(p["name"])).replace("{{description}}", html.escape(p["tagline"]))
    return HTMLResponse(doc, headers={"Cache-Control": "no-cache"})


for _route, _file in (("/about", "about.html"), ("/register", "register.html"), ("/login", "login.html"),
                      ("/portal", "portal.html"), ("/admin", "admin.html"), ("/contact", "contact.html"),
                      ("/who-we-serve", "who-we-serve.html"), ("/engagements", "engagements.html"), ("/brochure", "brochure.html"),
                      ("/insights/human-capital", "insights/human-capital.html")):
    app.add_api_route(_route, (lambda f: (lambda: page(f)))(_file), include_in_schema=False, methods=["GET"])


def not_found():
    return FileResponse(os.path.join(WEB, "404.html"), status_code=404)


app.mount("/", StaticFiles(directory=WEB), name="web")


@app.exception_handler(404)
async def nf(request, exc):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"error": getattr(exc, "detail", "Not found")}, status_code=404)
    return not_found()
