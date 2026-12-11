from pathlib import Path
from playwright.sync_api import sync_playwright

html = Path('awd-lstm-paper.html').resolve().as_uri()

with sync_playwright() as p:
    browser = p.chromium.launch()
    for width in (375, 430):
        page = browser.new_page(viewport={"width": width, "height": 900})
        page.goto(html, wait_until="load")
        page.wait_for_timeout(500)
        data = page.evaluate("""() => {
          const tables = [...document.querySelectorAll('table')].map((t,i) => ({
            i, sw: t.scrollWidth, cw: t.clientWidth, rows: t.rows.length,
            cols: t.rows[0] ? t.rows[0].cells.length : 0
          }));
          const imgs = [...document.querySelectorAll('img')].map((im,i) => ({
            i, nw: im.naturalWidth, w: im.clientWidth, complete: im.complete
          }));
          return {
            innerWidth: window.innerWidth,
            bodyScroll: document.body.scrollWidth,
            docScroll: document.documentElement.scrollWidth,
            tables, imgs,
            maxTableOverflow: Math.max(0, ...tables.map(t => t.sw - t.cw)),
            badTables: tables.filter(t => t.sw > t.cw + 1).length,
            badImgs: imgs.filter(im => !im.complete || im.nw === 0).length,
            links: document.querySelectorAll('a').length,
            classes: document.querySelectorAll('[class]').length,
            pre: document.querySelectorAll('pre').length,
            code: document.querySelectorAll('code').length,
          };
        }""")
        print(f"--- width {width} ---")
        print("inner", data["innerWidth"], "body", data["bodyScroll"], "doc", data["docScroll"])
        print("tables", len(data["tables"]), "bad", data["badTables"], "maxOverflow", data["maxTableOverflow"])
        print("imgs", len(data["imgs"]), "bad", data["badImgs"], "naturalWidths", sorted({i["nw"] for i in data["imgs"]}))
        print("links", data["links"], "classes", data["classes"], "pre", data["pre"], "code", data["code"])
        for t in data["tables"]:
            if t["sw"] > t["cw"] + 1:
                print("OVERFLOW", t)
        page.close()
    browser.close()
