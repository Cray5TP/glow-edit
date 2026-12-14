"""Renders the README images from the HTML files here. Run analysis/bench.py first, then:
   python make_frames.py   (frames and demo GIF)  ->  python render.py  ->  python gif.py"""
import json, pathlib, sys
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).parent
OUT = HERE.parent
# name -> (width, height, html file with optional #hash, output name)
SIZES = {"hero": (1280, 640, "hero.html", "hero"), "results": (1280, 720, "results.html", "results"),
         "fig1": (1280, 560, "fig.html#1", "fig1-stage-time"), "fig2": (1280, 560, "fig.html#2", "fig2-cut-detection"),
         "fig3": (1280, 560, "fig.html#3", "fig3-bloom-profile"), "fig4": (1280, 560, "fig.html#4", "fig4-escaping")}

if __name__ == "__main__":
    data = json.loads((HERE.parent.parent / "analysis" / "results.json").read_text(encoding="utf-8"))
    (HERE / "data.js").write_text("const DATA = " + json.dumps(data) + ";", encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(device_scale_factor=2)
        for n in sys.argv[1:] or list(SIZES):
            w, h, html, out = SIZES[n]
            page.set_viewport_size({"width": w, "height": h})
            page.goto((HERE / html.split("#")[0]).as_uri() + ("#" + html.split("#")[1] if "#" in html else ""))
            page.reload()
            page.wait_for_load_state("networkidle")
            page.evaluate("document.fonts.ready")
            page.screenshot(path=str(OUT / f"{out}.png"), clip={"x": 0, "y": 0, "width": w, "height": h})
            print("wrote", OUT / f"{out}.png")
        b.close()
