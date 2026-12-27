"""Teste do HTML em memória, com a rede desligada."""
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which("chromium"))
    page = browser.new_page(viewport={"width": 1200, "height": 880}, offline=True)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_content((ROOT / "16C.html").read_text())
    number = page.locator("#number")

    def check(seq, result):
        for key in seq.split():
            page.locator('[data-key="' + key + '"]').click()
        expect(number).to_have_attribute("aria-label", result)

    def reset():
        page.locator("#reset").click()
        page.locator("#clear").click()

    expect(page.locator(".key")).to_have_count(39)
    check("", "0")
    check("F F ENTER 1 + DEC", "256")
    page.wait_for_timeout(160)
    page.locator("main").screenshot(path=str(ROOT / "simulador.png"))
    reset()
    check("8 f STO F F DEC", "-1")
    check("f 3", "255")
    reset()
    check("f RCL 4 2 g OCT", "1.4142")
    reset()
    check("0 f STO f 3 0 f - ENTER 3 / DEC", "36517205")
    page.locator("#showStack").click()
    expect(page.locator("#values")).to_contain_text("6148914691236517205")
    page.keyboard.press("Escape")
    reset()
    page.set_viewport_size({"width": 400, "height": 760})
    check("g R/S ENTER * g R/S 7 R/S", "31")
    reset()
    for key in ["2", "Enter", "3", "Shift++"]:
        page.keyboard.press(key)
    check("", "5")
    assert not errors, errors
    browser.close()
    print("OK")
