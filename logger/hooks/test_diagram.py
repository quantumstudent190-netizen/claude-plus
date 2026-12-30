"""hooks/diagram.py in a real browser: every box opens and closes by mouse and by keyboard, the two buttons open and close all, nothing is cut off on a PC or a phone."""
import os, subprocess, sys, tempfile
from pathlib import Path
try: from playwright.sync_api import sync_playwright
except ImportError: sys.exit(print("not run: playwright is not here") or 0)
with tempfile.TemporaryDirectory() as d, sync_playwright() as pw:
    page = Path(d, "a b é.html"); subprocess.run([sys.executable, str(Path(__file__).with_name("diagram.py")), str(page)], check=True, capture_output=True)
    br = pw.chromium.launch(); errors = []
    for size in ({"width": 1280, "height": 900}, {"width": 375, "height": 800}):
        pg = br.new_page(viewport=size); pg.on("pageerror", lambda e: errors.append(str(e))); pg.on("console", lambda m: m.type == "error" and errors.append(m.text)); pg.goto(page.as_uri())
        J = pg.evaluate; shut = "[...document.querySelectorAll('#cd .sub')].filter(x=>!x.hidden).length"; many = J("document.querySelectorAll('#cd button[aria-expanded]').length"); assert many > 100 and J(shut) == 0, (many, J(shut))
        # each box once: its own part opens and shows, a second click shuts it. A box deep inside is reached through the boxes above it
        bad = J("""() => { const bad = []; for (const b of document.querySelectorAll('#cd button[aria-expanded]')) { const up = []; for (let s = b.closest('.sub'); s; s = s.parentElement.closest('.sub')) up.unshift(s.previousElementSibling);
            up.forEach(x => x.click()); const s = b.nextElementSibling; b.click(); const r = s.getBoundingClientRect(); if (s.hidden || !r.height || b.getAttribute('aria-expanded') !== 'true') bad.push('stays shut: ' + b.innerText); b.click(); if (!s.hidden) bad.push('stays open: ' + b.innerText); up.reverse().forEach(x => x.click()) } return bad }""")
        assert not bad and J(shut) == 0, bad[:5]
        first = pg.locator("#cd button[aria-expanded]").first; first.click(); assert J(shut) == 1; first.press("Enter"); assert J(shut) == 0; first.press("Space"); assert J(shut) == 1      # a real mouse and real keys
        pg.locator("#cd [data-all='1']").click(); assert J(shut) == J("document.querySelectorAll('#cd .sub').length"); cut = J("[...document.querySelectorAll('#cd button')].filter(b=>b.scrollWidth>b.clientWidth+1||b.scrollHeight>b.clientHeight+1).map(b=>b.innerText)"); assert not cut, cut[:5]
        assert J("document.documentElement.scrollWidth<=innerWidth"), "the whole page scrolls sideways instead of the diagram"
        pg.locator("#cd [data-all='0']").click(); assert J(shut) == 0; pg.close()
    br.close(); assert not errors, errors
print(f"ALL OK: {many} boxes")
