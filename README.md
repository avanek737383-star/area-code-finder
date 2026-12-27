# Area Code Finder

3D globe of North American area codes for Andrew's Service Launcher.
Andrew's idea (Dec 22, 2026): *"we've made a lot of persistent globes…
What if new dedicated service Area Code Finder… pan and zoom to view
countries and states and provinces with their applicable area codes…
if I'm like yo this scam call center dashboard # where is it?"*

- Drag to spin, pinch to zoom. Country labels from far out; state/province
  boundaries (US / Canada / Mexico) and area-code labels as you zoom in.
  Overlay codes sharing a centroid label together (212/646/917).
- **Paste a phone number, area code, city, or state** — the globe flies to
  it and shows the region, main city, and overlay codes. Toll-free and
  non-geographic codes say so instead of pretending to be a place.
  International `+` numbers resolve to country level for ~55 calling codes.
- Shaded regions are real area-code boundaries (public-domain UCLA
  Geoportal NANP dataset, 2015, ~2007-era geometry, simplified to
  ~45k points / 0.8 MB gzipped by `tools/build_code_boundaries.py`):
  335 codes have their own polygon, 118 overlay codes share their
  parent territory, 721 (Sint Maarten) keeps a labeled approximation.
- Tap a shaded region for its area code; tap any other country for its
  name + ITU calling code (+7 Russia, +234 Nigeria, ...); ocean tap
  dismisses. Desktop hover shows a tooltip for regions/countries.
- Land always drawn: bundled Natural Earth (public domain) world land
  painted as a canvas texture on the sphere itself, state/province
  outlines as paths, and only the area-code cells as polygon meshes
  (v1.4.0). The old stack of ~660 translucent caps flashed, lost big
  provinces (Saskatchewan chord-dipped below the land layer) and made
  zoom labels take seconds; cells now sit higher with 2-degree cap
  curvature, transitions are off, label sprites are cached/quantized,
  and pinch is dolly-rotate with the orbit target locked at center so
  panning can't drift off to Greenland.
- Round 2 (v1.6.0, Dec 27, 2026): coastline alignment (raised cell/
  boundary/label layers lowered to near-surface so fills, outlines and
  the land texture register at the limb; land texture 4096px, no white
  coast stroke); labels stop popping (tier hysteresis, stable
  region-size declutter priority instead of distance-to-center, code
  labels fade in over a band, larger minimum sizes); country names at
  every zoom tier, not just far out; every landmass named at runtime
  (label-point-in-polygon match) with calling codes for all 232
  countries/territories; desktop hover tooltip; usage hints removed;
  phantom-spin guard (missed pointerup outside the window no longer
  leaves OrbitControls rotating under a bare mousemove).
- App-ification (v1.5.0, Dec 27, 2026): no in-app name header (the
  Aero window/phone already names it); search is a large visible
  top-center pill on desktop (top bar on phone) with descriptive
  placeholder, results card docks bottom-right on desktop; UI chrome
  follows auto light/dark. Globe canvas now tracks window resize /
  maximize / orientation and fills the whole window (initial altitude
  fits aspect ratio) instead of staying chopped at its launch size
  with a dead band below. State/province labels are smaller and
  decluttered when zoomed out, and area-code labels gate per-region:
  a code appears only when its territory is big enough on screen to
  read (region size vs camera altitude), so big western territories
  label early, cramped eastern codes fade in as you zoom to them,
  and shown codes are larger/clearer. Selected code always labels.
- Load-crash fix (v1.4.1, Dec 24, 2026): Andrew came back in and the
  globe stuck at 68% ("Building Earth...") because the boundary-path
  chain called two globe.gl methods that don't exist. Corrected to
  `pathPointAlt` / `pathTransitionDuration`, and dropped
  `pathStroke(1)` (angular degrees, not pixels — default 1px line).
- Flat solid basemap (v1.3.0): no satellite imagery, topology bump, or
  starfield — a plain slate sphere on a solid dark background with
  strong flat region shades, so boundaries and labels stay easy to see.
- Every card carries the honest caveat: caller ID can be spoofed and
  numbers move — this is where a code was assigned, not proof of a caller.

Same globe stack as Weather Globe (globe.gl + three.js, phone-side WebGL,
DPR capped, no auto-rotate). Data is bundled, no runtime network dependency:
486 NANP codes (454 geographic mapped) from BlueRival/areacodes (MIT),
built from NANPA + CNAC + GeoNames (CC BY 4.0); boundaries from Andrew's
Earth & Mars Globe data. Regenerate with `tools/build_data.py`.

Persistent OpenRC service on the NUC, internal 8135,
Tailscale Serve HTTPS 8501 tailnet-only. Service Launcher card #41.
