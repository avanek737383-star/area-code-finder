#!/usr/bin/env python3
"""Area Code Finder tests: data integrity + server endpoints. No network."""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
fails = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


data = json.load(open(os.path.join(BASE, "data/area-codes.json")))
codes = {c["code"]: c for c in data["codes"]}
check("486 codes loaded", len(codes) == 486)
check("454 geographic mapped", sum(1 for c in codes.values() if c["lat"]) == 454)
c516 = codes["516"]
check("516 is NY / Long Island", c516["region"] == "NY" and "Long Island" in c516["note"])
check("616 is Grand Rapids MI", codes["616"]["city"] == "Grand Rapids"
      and codes["616"]["region"] == "MI")
check("416 is Toronto ON", codes["416"]["city"] == "Toronto"
      and codes["416"]["region"] == "ON")
check("800 toll-free, no location", codes["800"]["type"] == "toll-free"
      and codes["800"]["lat"] is None)
check("overlays present (212)", "646" in codes["212"]["overlays"])
check("Caribbean present (876 JM)", codes["876"]["country"] == "JM")
check("all mapped coords sane", all(-90 <= c["lat"] <= 90 and -180 <= c["lng"] <= 180
                                    for c in codes.values() if c["lat"]))

boundaries = json.load(open(os.path.join(BASE, "data/boundaries.json")))
check("96 NA state/province boundaries", len(boundaries["features"]) == 96)
names = {f["properties"]["name"] for f in boundaries["features"]}
check("Michigan + Ontario + Jalisco boundaries",
      {"Michigan", "Ontario", "Jalisco"} <= names)

html = open(os.path.join(BASE, "index.html")).read()
check("search parser present", "function parseQuery" in html)
check("spoofing caveat present", "spoofed" in html)
check("launcher ready signal", "launcher-service-ready" in html)
check("no auto-rotate", "c.autoRotate=false" in html)
# v1.0.1: loading bar fill + % from same value; real stages reported to
# launcher overlay; 100% only after rendered frames (Andrew Dec 22)
check("loading bar synced", "loadfill" in html and "$('#loadfill').style.width=p+'%'" in html)
check("reports progress to launcher", "launcher-service-progress" in html)
check("100 after frames", html.index("requestAnimationFrame") < html.index("progress(100"))
# v1.0.1 lag: DPR cap, cheaper points, polygons culled zoomed out
check("dpr cap 1.25", "Math.min(1.25" in html)
check("no polygon data swap cull", "polysOn" not in html and "polygonsData(feats)" not in html)
# v1.0.2: label tiers by zoom (countries far, states mid, codes close)
check("label tiers", "alt>0.7" in html and "function declutter" in html)
# v1.0.3: constant screen-size labels; Voronoi shading replaces pin dots
check("zoom-compensated labels", "function applyZoomScale" in html and "d.size*zoomK" in html)
check("voronoi shading", "function buildCells" in html and "onPolygonClick" in html)
check("no pin points", "pointsData" not in html)
check("shading labeled approximate", "Shaded region is approximate" in html)
# v1.1.0: real public-domain NANP boundaries bundled; overlay codes share
# parent territory; only 721 falls back to Voronoi approximation
cb = json.load(open(os.path.join(BASE, "data/code-boundaries.json")))
check("335 real boundary territories", len(cb["features"]) == 335)
check("coverage counts", cb["coverage"] == {"mapped": 454, "real": 335,
      "overlay": 118, "fallback": ["721"]})
covered = {code for f in cb["features"] for code in f["properties"]["codes"]}
check("453 of 454 codes covered by real shapes", len(covered) == 453
      and "721" not in covered)
check("363 overlays 516 territory", any(
      f["properties"]["code"] == "516" and "363" in f["properties"]["codes"]
      for f in cb["features"]))
check("616 has own polygon", any(f["properties"]["code"] == "616"
      for f in cb["features"]))
check("boundaries file phone-sized (<1MB)",
      os.path.getsize(os.path.join(BASE, "data/code-boundaries.json")) < 1_000_000)
check("real boundary caveat", "real boundary from a public-domain" in html)
check("overlay caveat", "is an overlay code" in html)
check("fetches code boundaries", "/data/code-boundaries.json" in html)
# v1.2.0: embedded header fits hub Awake/X line; no phantom selection on
# swipe/pinch release; 721 fallback winding fixed (amber wash); regions
# fade in; centroid dots removed; tap hits shaded polygon
check("no in-app name header", "<h1>" not in html and "☎️ Area Code Finder</h1>" not in html)
check("tap guard", "function genuineTap" in html and "suppressUntil" in html)
check("fallback winding clockwise", "const a=-i/24*2*Math.PI" in html)
check("no cell fade rebuilds", "updateCellFade" not in html and "cellBucket" not in html)
check("no label dots", "labelDotRadius(()=>0)" in html and ".12:.04" not in html)
check("tap polygon hit-test", "function cellAt" in html and "geomContains" in html)
# v1.3.0: satellite imagery basemap removed -- flat solid sphere/background,
# much stronger flat region shades; regions/labels/search/tap unchanged
check("no satellite imagery", "earth-blue-marble" not in html
      and "globeImageUrl" not in html and "bumpImageUrl" not in html
      and "earth-topology" not in html)
check("no starfield background", "night-sky" not in html
      and "backgroundImageUrl" not in html)
check("flat solid background + sphere",
      "backgroundColor('#070d18')" in html
      and "globeMaterial(new THREE.MeshPhongMaterial" in html
      and "map:tex" in html)
_alphas=[float(a) for a in re.findall(
    r"CELL_COLORS=\[(.*?)\];", html, re.S)[0].split("rgba(")[1:]
    for a in [re.search(r",([0-9.]+)\)", a).group(1)]]
check("region shades strong (alpha>=.58)", len(_alphas)==5
      and all(a>=0.58 for a in _alphas))
check("selected region strong", "rgba(245,158,11,.90)" in html)
check("version 1.6.0 in UI + VERSION",
      "v1.6.0" in html
      and open(os.path.join(BASE, "VERSION")).read().strip()=="1.6.0")
# v1.5.0 app-ification (Andrew Dec 27): visible large search, desktop
# top-center, auto light/dark chrome, globe fills window on resize,
# smaller decluttered state labels, per-region code-label gating.
check("search placeholder descriptive",
      'placeholder="Search code, number, city or state"' in html)
check("search pill visible + large",
      "min-height:56px" in html and "background:var(--search)" in html
      and "border:1.5px solid var(--border)" in html
      and "background:#111c" not in html)
check("desktop search top-center + card docked",
      "@media(min-width:900px)" in html and "translateX(-50%)" in html
      and "width:min(620px" in html)
check("auto light/dark chrome",
      "prefers-color-scheme:light" in html and "--search:" in html)
check("globe resize fills window",
      "function resizeGlobe" in html
      and "globe.width(window.innerWidth).height(window.innerHeight)" in html
      and "addEventListener('resize',scheduleResize)" in html
      and "visualViewport" in html and "ResizeObserver" in html
      and "height:100dvh" in html)
check("initial altitude fits aspect", "function fitAltitude" in html)
check("state labels readable, not giant",
      "alt>1.15?.40:.46" in html and "size:.72" not in html)
check("code labels per-region size gate + fade band",
      "function geomSizeDeg" in html and "regionSize" in html
      and "(ratio-2.9)/0.9" in html and "size:.62" in html)
# v1.3.1: land always drawn (Andrew Dec 23: provinces faded/vanished
# panning, labels floated on bare sphere, flashing above Maine).
# One stable polygon set, world land bundled, cell alpha quantized,
# layer altitudes separated, reveal only after land+labels render.
wl = json.load(open(os.path.join(BASE, "data/world-land.json")))
check("world land bundled", len(wl["features"]) >= 200
      and all(f["properties"]["kind"] == "land" for f in wl["features"]))
check("fetches world land", "/data/world-land.json" in html)
check("polygons set once", "polysSet" in html
      and html.count("polygonsData(") == 1)
check("land is sphere texture", "function landCanvas" in html
      and "CanvasTexture" in html and "worldLand.features" in html)
check("boundaries are paths not caps", "function drawBoundaries" in html
      and "pathsData(paths)" in html)
check("cells only polygon meshes", "polygonsData(cells)" in html)
check("cell altitude + curvature", ".polygonAltitude(.002)" in html
      and "polygonCapCurvatureResolution(2)" in html)
check("transitions off", "polygonsTransitionDuration(0)" in html
      and "labelsTransitionDuration(0)" in html
      and "pathTransitionDuration(0)" in html)
# v1.4.1: Andrew stuck at 68% -- invented globe.gl method names threw
# in drawBoundaries before reveal. Real API: pathPointAlt (not
# pathAltitude), pathTransitionDuration singular (not paths...).
check("paths API names real", ".pathPointAlt(.0035)" in html
      and ".pathAltitude(" not in html
      and ".pathsTransitionDuration(" not in html
      and ".pathStroke(1)" not in html)
check("pinch dolly-rotate no pan drift", "TOUCH.DOLLY_ROTATE" in html
      and "DOLLY_PAN" not in html and "c.target.set(0,0,0)" in html)
check("labels cached + quantized zoom", "labelCache" in html
      and "zoomBucket" in html and "lastLabelView" in html)
check("reveal after render", "#loading.done" in html
      and html.index("refreshLabels(true);") < html.index("progress(100"))
# v1.6.0 round 2 (Andrew Dec 27): coastline alignment, label hysteresis
# + stable priority + fade, hover tooltip, no hints, phantom-spin guard,
# worldwide country names + calling codes, ocean tap dismisses.
check("no usage hints", "Drag to spin" not in html and 'id="hint"' not in html)
check("coastline layers near surface",
      ".polygonAltitude(.002)" in html and ".pathPointAlt(.0035)" in html
      and ".labelAltitude(.006)" in html and "W=4096" in html
      and "ctx.stroke()" not in html)
check("label tier hysteresis", "labelTier" in html and "alt<1.22" in html
      and "alt>1.5" in html)
check("stable declutter priority", "b.prio-a.prio" in html)
check("country labels every tier", "countryLabels" in html
      and "United States','Canada','Mexico" in html)
check("hover tooltip", "function hoverTip" in html and 'id="tip"' in html
      and "toGlobeCoords" in html)
check("phantom spin guard", "e.buttons===0&&downPos" in html
      and "Phantom spin guard" in html)
check("country identification", "function buildLand" in html
      and "function countryAt" in html)
check("ocean tap dismisses, no nearest card",
      "Nearest area codes" not in html and "showCountry(name)" in html)
_cc = json.loads(re.search(r"const CALLING_CODES=(\{.*?\});", html, re.S).group(1))
_countries = json.load(open(os.path.join(BASE, "data/countries.json")))
check("calling codes for all 232 countries",
      len(_cc) == 232 and all(c["name"] in _cc for c in _countries)
      and _cc["Russia"] == "7" and _cc["Nigeria"] == "234"
      and _cc["Brazil"] == "55" and _cc["United States"] == "1")
# Extract inline JS and syntax-check it with node when available.
js = re.search(r"<script>(.*)</script>", html, re.S).group(1)
with open("/tmp/acf-check.js", "w") as f:
    f.write(js)
node = subprocess.run(["node", "--check", "/tmp/acf-check.js"],
                      capture_output=True, text=True)
check("inline JS parses (node --check)", node.returncode == 0)
if node.returncode:
    print(node.stderr[:500])

# Server smoke test on its real port if free; otherwise import-only.
proc = subprocess.Popen([sys.executable, os.path.join(BASE, "server.py")],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    ok = False
    for _ in range(30):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8135/healthz", timeout=2) as r:
                health = json.load(r)
            ok = health["ok"] and health["service"] == "area-code-finder"
            break
        except Exception:
            time.sleep(0.2)
    check("healthz answers", ok)
    if ok:
        with urllib.request.urlopen("http://127.0.0.1:8135/", timeout=2) as r:
            check("index serves", b"Area Code Finder" in r.read())
        with urllib.request.urlopen(
                "http://127.0.0.1:8135/data/area-codes.json", timeout=2) as r:
            check("data serves", json.load(r)["count"] == 486)
        req = urllib.request.Request(
            "http://127.0.0.1:8135/data/code-boundaries.json",
            headers={"Accept-Encoding": "gzip"})
        with urllib.request.urlopen(req, timeout=2) as r:
            import gzip as _gz
            body = _gz.decompress(r.read())
            check("code boundaries serve gzipped",
                  r.headers.get("Content-Encoding") == "gzip"
                  and len(json.loads(body)["features"]) == 335)
finally:
    proc.terminate()

print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
