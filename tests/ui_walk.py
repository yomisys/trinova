"""Playwright walkthrough against a running server. Usage: python tests/ui_walk.py [base_url] [admin_pw]"""
import os
import sys
import time

from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8900"
ADMIN_PW = sys.argv[2] if len(sys.argv) > 2 else ""
OUT = os.path.join(os.path.dirname(__file__), "shots")
errors = []


def shot(page, name, full=True):
    page.wait_for_timeout(900)
    page.screenshot(path=os.path.join(OUT, name + ".png"), full_page=full)
    print("shot", name)


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1366, "height": 860})
    page = ctx.new_page()
    page.on("pageerror", lambda e: errors.append("pageerror: %s" % e))
    page.on("console", lambda m: m.type == "error" and errors.append("console: %s" % m.text))

    page.goto(BASE + "/")
    shot(page, "01-home")
    page.goto(BASE + "/programmes")
    shot(page, "02-programmes")
    page.goto(BASE + "/programmes/executive-transformation")
    shot(page, "03-programme-detail")

    # registration flow
    page.goto(BASE + "/register?programme=leadership-pipeline")
    page.wait_for_selector('input[name="programme"]', state='attached')
    shot(page, "04-register-step1", full=False)
    page.click("#next")  # empty submit -> validation
    page.wait_for_timeout(300)
    assert page.locator(".field.invalid").count() >= 1
    email = "hr%d@zenith-test.com" % int(time.time())
    page.fill("#c-name", "Zenith Test Bank Plc")
    page.select_option("#c-industry", index=1)
    page.select_option("#c-size", index=3)
    page.fill("#c-city", "Lagos")
    page.click("#next")
    page.fill("#u-name", "Ngozi Adeyemi")
    page.fill("#u-title", "Head of Learning")
    page.fill("#u-email", email)
    page.fill("#u-phone", "08031234567")
    page.fill("#u-pw", "secret123")
    page.fill("#u-pw2", "secret123")
    page.click("#next")
    page.wait_for_selector('input[name="cohort"]')
    page.locator('input[name="cohort"]').first.check()
    page.fill("#r-count", "4")
    page.fill("#r-obj", "Build a bench of branch managers ready for regional roles.")
    shot(page, "05-register-programme")
    page.click("#next")
    shot(page, "06-register-review", full=False)
    page.check("#agree")
    page.click("#next")
    page.wait_for_selector("#done:not([hidden])")
    ref = page.inner_text("#done-ref")
    print("registered", ref)
    shot(page, "07-register-done", full=False)

    # portal: add participants
    page.click("#done-portal")
    page.wait_for_selector(".reg-card")
    page.wait_for_timeout(600)
    page.click("summary")
    page.fill("textarea[data-paste]", "Name, Email, Title\nTunde Bakare, tunde@zenith-test.com, Branch Manager\nAmaka Eze\tamaka@zenith-test.com\tOps Lead")
    page.click("[data-import]")
    page.click("[data-save]")
    page.wait_for_timeout(800)
    assert "2 of 4" in page.inner_text(".reg-card")
    shot(page, "08-portal")
    page.click("#logout")
    page.wait_for_url(BASE + "/")

    # admin
    if ADMIN_PW:
        page.goto(BASE + "/admin")
        page.fill("#a-email", os.environ.get("ADMIN_EMAIL", "admin@trinova.local"))
        page.fill("#a-pw", ADMIN_PW)
        page.click("#admin-login button")
        page.wait_for_selector("#app:not([hidden]) .stat")
        shot(page, "09-admin-overview")
        page.click('[data-tab="registrations"]')
        page.wait_for_selector("#reg-table [data-reg]")
        page.locator("#reg-table [data-reg]").first.click()
        page.wait_for_selector("#e-status")
        page.select_option("#e-status", "confirmed")
        page.fill("#e-note", "Venue: Eko Hotel, Victoria Island. Arrive 8:30am.")
        shot(page, "10-admin-drawer", full=False)
        page.click("#reg-edit button")
        page.wait_for_function("document.querySelector('#reg-table').innerText.toLowerCase().includes('confirmed')", timeout=10000)
        page.click('[data-tab="cohorts"]')
        shot(page, "11-admin-cohorts")

    # mobile
    m = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    mp = m.new_page()
    mp.on("pageerror", lambda e: errors.append("mobile pageerror: %s" % e))
    mp.goto(BASE + "/")
    shot(mp, "12-mobile-home", full=False)
    mp.click(".nav-toggle")
    shot(mp, "13-mobile-menu", full=False)
    mp.goto(BASE + "/register")
    mp.wait_for_selector("#c-name")
    shot(mp, "14-mobile-register", full=False)
    sw = mp.evaluate("document.documentElement.scrollWidth")
    print("mobile scrollWidth", sw)
    b.close()

print("ERRORS:", errors or "none")
