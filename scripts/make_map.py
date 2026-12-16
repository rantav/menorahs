#!/usr/bin/env python3
"""Generate the Finland → Israel map SVG and inject it into index.html.

Input: Natural Earth 1:50m admin-0 countries GeoJSON
  https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson

Usage:
    python3 scripts/make_map.py path/to/ne_50m_admin_0_countries.geojson

The SVG replaces the text between <!-- MAP:START --> and <!-- MAP:END -->.
Labels carry data-i18n keys so the page's language switch translates them.
"""
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAUTAVAARA = (28.2983, 63.4936)   # lon, lat
JERUSALEM = (35.2137, 31.7683)

W, H = 1000, 700
FIN_BOX = dict(top=40, height=620, cx=250)
ISR_BOX = dict(top=210, height=400, cx=800)


def rings(geom):
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [poly[0] for poly in polys]  # outer rings only


def projector(rs, box):
    lons = [p[0] for r in rs for p in r]
    lats = [p[1] for r in rs for p in r]
    lat_mid = (min(lats) + max(lats)) / 2
    k = math.cos(math.radians(lat_mid))
    s = box["height"] / (max(lats) - min(lats))
    width = (max(lons) - min(lons)) * k * s
    x0 = box["cx"] - width / 2

    def proj(lon, lat):
        return (x0 + (lon - min(lons)) * k * s, box["top"] + (max(lats) - lat) * s)

    bbox = (x0, box["top"], width, box["height"])
    return proj, bbox, s


def path_d(rs, proj):
    out = []
    for r in rs:
        pts, last = [], None
        for lon, lat in r:
            x, y = proj(lon, lat)
            p = (round(x, 1), round(y, 1))
            if p != last:
                pts.append(p)
                last = p
        if len(pts) < 3:
            continue
        out.append("M" + "L".join(f"{x:g},{y:g}" for x, y in pts) + "Z")
    return "".join(out)


def haversine_km(a, b):
    lon1, lat1, lon2, lat2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def star_of_david(cx, cy, r):
    def tri(rot):
        return " ".join(
            f"{cx + r * math.cos(math.radians(rot + 120 * i)):.1f},{cy + r * math.sin(math.radians(rot + 120 * i)):.1f}"
            for i in range(3))
    sw = r * 0.22
    return (f'<polygon points="{tri(-90)}" fill="none" stroke="#0038b8" stroke-width="{sw:.1f}" stroke-linejoin="miter"/>'
            f'<polygon points="{tri(90)}" fill="none" stroke="#0038b8" stroke-width="{sw:.1f}" stroke-linejoin="miter"/>')


def main(src):
    data = json.load(open(src))
    feats = {f["properties"]["ISO_A3"]: f for f in data["features"]}
    fin = rings(feats["FIN"]["geometry"])
    isr = rings(feats["ISR"]["geometry"])

    pf, (fx, fy, fw, fh), _ = projector(fin, FIN_BOX)
    pi, (ix, iy, iw, ih), _ = projector(isr, ISR_BOX)
    rx, ry = pf(*RAUTAVAARA)
    jx, jy = pi(*JERUSALEM)
    km = round(haversine_km(RAUTAVAARA, JERUSALEM), -1)

    # Finnish flag: Nordic cross, bars ~16% of shape width
    bar = fw * 0.17
    vx = fx + fw * 0.36
    hy = fy + fh * 0.62
    # Israeli flag: stripes near top and bottom, star in the wide middle
    stripe = ih * 0.07
    sy = pi(34.95, 31.25)[1]

    # Arc of light from Rautavaara to Jerusalem
    mx, my = (rx + jx) / 2, min(ry, jy) - 300
    arc = f"M{rx:.1f},{ry:.1f} Q{mx:.1f},{my:.1f} {jx:.1f},{jy:.1f}"
    # point on the arc at t=.5 for the distance label
    lx = 0.25 * rx + 0.5 * mx + 0.25 * jx
    ly = 0.25 * ry + 0.5 * my + 0.25 * jy

    svg = f'''<svg class="map" viewBox="0 0 {W} {H}" role="img" aria-labelledby="map-title">
  <title id="map-title" data-i18n="mapTitle">Map: Rautavaara, Finland, linked by an arc of light to Jerusalem, Israel</title>
  <defs>
    <path id="fin-shape" d="{path_d(fin, pf)}"/>
    <path id="isr-shape" d="{path_d(isr, pi)}"/>
    <clipPath id="clip-fin"><use href="#fin-shape"/></clipPath>
    <clipPath id="clip-isr"><use href="#isr-shape"/></clipPath>
    <filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    <filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="14"/></filter>
    <radialGradient id="flame-g"><stop offset="0" stop-color="#fff6d8"/><stop offset=".45" stop-color="#ffb547"/><stop offset="1" stop-color="#ffb547" stop-opacity="0"/></radialGradient>
    <linearGradient id="arc-g" x1="0" x2="1"><stop offset="0" stop-color="#ffb547"/><stop offset="1" stop-color="#9fc0ff"/></linearGradient>
  </defs>

  <g class="graticule">
    {"".join(f'<line x1="0" x2="{W}" y1="{pf(0, lat)[1]:.1f}" y2="{pf(0, lat)[1]:.1f}"/><text x="8" y="{pf(0, lat)[1] - 6:.1f}">{lat}°N</text>' for lat in (60, 65, 70))}
    {"".join(f'<line x1="{W/2}" x2="{W}" y1="{pi(0, lat)[1]:.1f}" y2="{pi(0, lat)[1]:.1f}"/><text x="{W - 8}" y="{pi(0, lat)[1] - 6:.1f}" text-anchor="end">{lat}°N</text>' for lat in (30, 32))}
  </g>

  <!-- Finland, dressed in its flag -->
  <g class="country">
    <use href="#fin-shape" class="halo" filter="url(#soft)"/>
    <g clip-path="url(#clip-fin)">
      <rect x="{fx - 5:.1f}" y="{fy - 5:.1f}" width="{fw + 10:.1f}" height="{fh + 10:.1f}" fill="#f4f7fc"/>
      <rect x="{vx:.1f}" y="{fy - 5:.1f}" width="{bar:.1f}" height="{fh + 10:.1f}" fill="#002f6c"/>
      <rect x="{fx - 5:.1f}" y="{hy:.1f}" width="{fw + 10:.1f}" height="{bar:.1f}" fill="#002f6c"/>
    </g>
    <use href="#fin-shape" class="coast"/>
    <text class="country-name" x="{fx + fw + 24:.1f}" y="{fy + 70:.1f}" data-i18n="finland">Finland</text>
  </g>

  <!-- Israel, dressed in its flag -->
  <g class="country">
    <use href="#isr-shape" class="halo" filter="url(#soft)"/>
    <g clip-path="url(#clip-isr)">
      <rect x="{ix - 5:.1f}" y="{iy - 5:.1f}" width="{iw + 10:.1f}" height="{ih + 10:.1f}" fill="#f4f7fc"/>
      <rect x="{ix - 5:.1f}" y="{iy + ih * 0.1:.1f}" width="{iw + 10:.1f}" height="{stripe:.1f}" fill="#0038b8"/>
      <rect x="{ix - 5:.1f}" y="{iy + ih * 0.83:.1f}" width="{iw + 10:.1f}" height="{stripe:.1f}" fill="#0038b8"/>
      {star_of_david(pi(34.95, 31.25)[0], sy, iw * 0.2)}
    </g>
    <use href="#isr-shape" class="coast"/>
    <text class="country-name" x="{ix + iw + 22:.1f}" y="{iy + 60:.1f}" data-i18n="israel">Israel</text>
  </g>

  <!-- arc of light -->
  <path class="arc-glow" d="{arc}" filter="url(#glow)"/>
  <path id="arc" class="arc" d="{arc}"/>
  <circle class="spark" r="5" fill="url(#flame-g)">
    <animateMotion dur="6s" repeatCount="indefinite" keyPoints="0;1" keyTimes="0;1" calcMode="spline" keySplines=".45 0 .55 1"><mpath href="#arc"/></animateMotion>
  </circle>
  <text class="distance" x="{lx:.1f}" y="{ly - 18:.1f}" text-anchor="middle" data-i18n="distance">≈ {int(km):,} km</text>

  <!-- places -->
  <g class="place">
    <circle cx="{rx:.1f}" cy="{ry:.1f}" r="22" fill="url(#flame-g)" class="pulse"/>
    <circle cx="{rx:.1f}" cy="{ry:.1f}" r="4.5" fill="#fff6d8"/>
    <text x="{rx - 16:.1f}" y="{ry - 16:.1f}" text-anchor="end" class="place-name" data-i18n="rautavaara">Rautavaara</text>
  </g>
  <g class="place">
    <circle cx="{jx:.1f}" cy="{jy:.1f}" r="18" fill="url(#flame-g)" class="pulse"/>
    <circle cx="{jx:.1f}" cy="{jy:.1f}" r="4" fill="#fff6d8"/>
    <text x="{ix - 14:.1f}" y="{jy + 6:.1f}" text-anchor="end" class="place-name" data-i18n="jerusalem">Jerusalem</text>
  </g>
</svg>'''

    html = ROOT / "index.html"
    s = html.read_text()
    s, n = re.subn(r"(<!-- MAP:START -->).*?(<!-- MAP:END -->)", lambda m: m.group(1) + "\n" + svg + "\n" + m.group(2), s, flags=re.S)
    if n != 1:
        sys.exit("markers <!-- MAP:START --> / <!-- MAP:END --> not found in index.html")
    html.write_text(s)
    print(f"map injected; Rautavaara → Jerusalem ≈ {int(km):,} km")


if __name__ == "__main__":
    main(sys.argv[1])
