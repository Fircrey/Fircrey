"""Banner en pixel art: Bogotá de noche y el personaje recorriendo los 4 pasos.

Historia (un ciclo):
  camina → 01 Entender (piensa, se enciende la bombilla) → 02 Diseñar (plano)
  → 03 Construir (se sienta a programar) → 04 Desplegar (salta de alegría y
  despega el cohete) → vuelve a empezar.

El fondo va incrustado como PNG nativo escalado con image-rendering: pixelated;
el personaje y el cohete son trazos SVG (nítidos en cualquier pantalla).
Recursos en assets/pixel/ (scripts/tools/make_pixel_assets.py). Requiere Pillow.
"""

from __future__ import annotations

import json
from pathlib import Path

import build_assets as ba
import pixel as px
import sprites as sp

PIX = Path(__file__).resolve().parent.parent / "assets" / "pixel"
S = 3                 # píxeles de pantalla por píxel nativo
GROUND = 143          # fila nativa del suelo
HS = 2                # px de pantalla por píxel nativo del personaje (más detalle que el fondo)
SPEED = 150           # px/s caminando
FLAME = [
    [".....ryyr.....", ".....ryyr.....", "......yy......", "......rr......", ".......r......"],
    ["....ryyyyr....", ".....ryyr.....", ".....ryyr.....", "......yy......", "......r......."],
]


def hero_img(name: str, anchors: dict[str, int]) -> str:
    """Pose del personaje con el origen en el centro de la cabeza y en la suela.

    Va como PNG ampliado x4 y suavizado al reducir: con píxeles tan pequeños, el
    vecino más próximo deformaría la cara cuando GitHub reduce el banner."""
    href, w, h = px.smooth_png(PIX / "hero" / f"{name}.png")
    return f'<image href="{href}" x="{-anchors[name] * HS}" y="{-h * HS}" width="{w * HS}" height="{h * HS}"/>'


def timeline(stops: list[tuple[float, float]], start_x: float) -> list[tuple[float, float]]:
    """[(t, x)] alternando llegada y salida de cada parada."""
    t, x = 0.0, start_x
    events = [(0.0, x)]
    for stop_x, wait in stops:
        t += abs(stop_x - x) / SPEED
        events.append((t, stop_x))
        t += wait
        events.append((t, stop_x))
        x = stop_x
    return events


def banner(t: dict, mobile: bool = False) -> str:
    """En móvil se recorta la parte derecha de la escena (Monserrate y el
    cohete), el nombre va en dos líneas y el recorrido es más corto."""
    bg_w, bg_h = 400, 169
    cx0 = 200 if mobile else 0  # columna nativa donde empieza el encuadre
    W, H = (bg_w - cx0) * S, bg_h * S
    m = 24 if mobile else 64
    d = ba.THEMES["dark"]

    anchors = json.loads((PIX / "hero" / "anchors.json").read_text())
    pose = lambda name: hero_img(name, anchors)
    bulb = px.from_png(PIX / "hero" / "bulb0.png")
    rocket = px.from_png(PIX / "rocket.png")
    rx, ry = (int(v) for v in (PIX / "rocket.txt").read_text().split())

    feet = GROUND * S
    rxs = (rx - cx0) * S  # x del cohete dentro del encuadre
    # x del centro de la cabeza en cada parada; entra por la izquierda y sale por la derecha
    stops_x = [140, 236, 330, rxs - 56] if mobile else [472, 648, 824, 1000]
    home, enter, leave_x = stops_x[0], -80, W + 80
    events = timeline(list(zip(stops_x, [2.4, 2.2, 3.8, 4.2])), enter)
    events.append((events[-1][0] + (leave_x - stops_x[3]) / SPEED, leave_x))
    period = round(events[-1][0] + 0.4, 2)
    arrive = [events[i][0] for i in range(1, 9, 2)]
    leave = [events[i][0] for i in range(2, 9, 2)]
    launch = arrive[3] + 0.7
    lift_end = launch + 2.4
    pct = lambda s: f"{100 * s / period:.3f}%"

    out = [f'<clipPath id="c"><rect width="{W}" height="{H}" rx="18"/></clipPath><g clip-path="url(#c)">',
           f'<image href="{px.png_data_uri(PIX / "bg-bogota.png")}" x="{-cx0 * S}" width="{bg_w * S}" height="{H}" '
           f'preserveAspectRatio="none" style="image-rendering:crisp-edges;image-rendering:pixelated"/>']
    for sx in stops_x if mobile else []:  # banderas de los 4 pasos (en escritorio se encienden los rótulos)
        out.append(f'<g shape-rendering="crispEdges">{px.sprite_svg(sp.FLAG, sp.FLAG_PAL, S, sx - 3, feet - len(sp.FLAG) * S)}</g>')

    flame = "".join(f'<g class="fl{i}">{px.sprite_svg(f, {"y": "#F2C14E", "r": "#F28C4B"}, S, 0, len(rocket) * S)}</g>'
                    for i, f in enumerate(FLAME))
    out.append(f'<g shape-rendering="crispEdges" transform="translate({rxs} {ry * S})"><g class="rocket">'
               f'{px.to_paths(rocket, S)}<g class="flame">{flame}</g></g></g>')

    walk_svg = "".join(f'<g class="wk{i}">{pose(f"walk{i}")}</g>' for i in range(4))
    type_svg = "".join(f'<g class="ty{i}">{pose(f"type{i}")}</g>' for i in range(2))
    head = -101 * HS  # coronilla
    bulb_svg = px.to_paths(bulb, S, -len(bulb[0]) * S // 2, head - len(bulb) * S - 4)
    blue_svg = px.sprite_svg(sp.BLUEPRINT, sp.BLUEPRINT_PAL, S, -18, head - len(sp.BLUEPRINT) * S - 6)
    out.append(f'<g transform="translate({home} {feet})"><g class="hero">'
               f'<g class="p-walk">{walk_svg}</g><g class="p-stand">{pose("stand0")}</g><g class="p-type">{type_svg}</g>'
               f'<g class="p-ready">{pose("cheer0")}</g><g class="p-jump"><g class="hop">{pose("cheer1")}</g></g>'
               f'<g shape-rendering="crispEdges"><g class="p-bulb">{bulb_svg}</g><g class="p-blue">{blue_svg}</g></g></g></g>')
    out.append("</g>")

    out.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="17.5" stroke="{t["border"]}"/>')
    k, o = 14, 10
    out.append(f'<path d="M{o} {o + k}V{o}H{o + k}M{W - o - k} {o}H{W - o}V{o + k}M{W - o} {H - o - k}V{H - o}H{W - o - k}'
               f'M{o + k} {H - o}H{o}V{H - o - k}" stroke="#22C3D6" stroke-width="1.5" stroke-opacity=".7"/>')

    def shadowed(face, s, x, y, size, fill, **kw):
        """Texto con sombra en escalón, al estilo pixel."""
        return ba.text(face, s, x + 3, y + 3, size, "#06121B", **kw) + ba.text(face, s, x, y, size, fill, **kw)

    role = "Cofundador y COO de Magnor"
    if mobile:
        out.append(shadowed(ba.MONO[500], "BOGOTÁ, COLOMBIA", m, 58, 18, d["muted"], track=0.08))
        out.append(shadowed(ba.SANS[700], "Jesús Nicolás", m, 118, 54, d["text"], track=-0.01))
        out.append(shadowed(ba.SANS[700], "Pachón Suárez", m, 174, 54, d["text"], track=-0.01))
        rsize, ry0 = 25, 214
        out.append(shadowed(ba.MONO[500], role, m, ry0, rsize, d["accent_text"]))
        cx = m + ba.MONO[500].width(role, rsize) + 6
        out.append(f'<rect class="cur" x="{ba._num(cx)}" y="{ry0 - 20}" width="11" height="24" fill="#22C3D6"/>')
        out.append(ba.text(ba.SANS[600], "De la idea a producción.", m, feet + 52, 30, d["text"]))
    else:
        out.append(shadowed(ba.MONO[500], "BOGOTÁ, COLOMBIA  ·  SOFTWARE A MEDIDA Y PRODUCTOS PROPIOS", m, 64, 15, "#C3D3E6", track=0.08))
        out.append(shadowed(ba.SANS[700], "Jesús Nicolás Pachón Suárez", m, 130, 62, "#FFFFFF", track=-0.01))
        out.append(shadowed(ba.MONO[500], role, m, 174, 25, "#5CE1EF"))
        cx = m + ba.MONO[500].width(role, 25) + 8
        out.append(f'<rect class="cur" x="{ba._num(cx)}" y="154" width="12" height="24" fill="#22C3D6"/>')
        out.append(ba.text(ba.SANS[600], "De la idea a producción.", m, feet + 48, 26, d["text"]))
        for i, (sx, (num, name, _)) in enumerate(zip(stops_x, ba.STEPS)):  # el paso activo se enciende
            for cls, fill in (("", "#A9C0CF"), (f' class="on{i}"', "#5CE1EF")):
                out.append(f'<g{cls}>{ba.label(f"{num} {name}", sx, feet + 46, fill, 16, anchor="middle")}</g>')

    # --- animación
    css = [px.cycle_css("wk", 4, 0.92), px.cycle_css("ty", 2, 0.36), px.cycle_css("fl", 2, 0.16),
           ".cur{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"]
    move = "".join(f"{pct(tt)}{{transform:translateX({x - home:.1f}px)}}" for tt, x in events)
    css.append(f".hero{{animation:path {period}s linear infinite}}@keyframes path{{{move}100%{{transform:translateX({leave_x - home}px)}}}}")

    def window(cls: str, spans: list[tuple[float, float]], base: int = 0) -> str:
        kf = "".join(f"{pct(a)}{{opacity:1}}{pct(b)}{{opacity:0}}" for a, b in spans)
        return f".{cls}{{opacity:{base};animation:v-{cls} {period}s steps(1) infinite}}@keyframes v-{cls}{{0%{{opacity:0}}{kf}}}"

    # celebración: se prepara y salta tres veces mientras sube el cohete
    jumps = [arrive[3] + 0.9 + j * 0.95 for j in range(3)]
    air = 0.6
    ready = [(a, b) for a, b in zip([arrive[3] + 0.5] + [j + air for j in jumps[:2]], jumps)]
    walking = [(leave[i - 1] if i else 0.0, arrive[i]) for i in range(4)] + [(leave[3], period)]
    css.append(window("p-walk", walking))
    css.append(window("p-stand", [(arrive[0], leave[0]), (arrive[1], leave[1]), (arrive[3], ready[0][0]), (jumps[2] + air, leave[3])], base=1))
    css.append(window("p-ready", ready))
    css.append(window("p-jump", [(j, j + air) for j in jumps]))
    if not mobile:
        ends = leave
        css.extend(window(f"on{i}", [(arrive[i], ends[i])]) for i in range(4))
    css.append(window("p-type", [(arrive[2], leave[2])]))
    css.append(window("p-bulb", [(arrive[0] + 0.6, leave[0])]))
    css.append(window("p-blue", [(arrive[1] + 0.3, leave[1])]))
    arc = [(0, 0), (0.2, -20), (0.35, -28), (0.5, -30), (0.65, -28), (0.8, -20), (1, 0)]
    hops = "".join(f"{pct(j + f * air)}{{transform:translateY({y}px)}}" for j in jumps for f, y in arc)
    css.append(f".hop{{animation:hop {period}s linear infinite}}@keyframes hop{{0%{{transform:translateY(0)}}{hops}100%{{transform:translateY(0)}}}}")
    up = ry * S + 140
    css.append(f".rocket{{animation:lift {period}s ease-in infinite}}@keyframes lift{{0%,{pct(launch)}{{transform:translateY(0);opacity:1}}"
               f"{pct(lift_end)}{{transform:translateY(-{up}px);opacity:1}}{pct(lift_end + 0.05)},{pct(period - 0.05)}{{transform:translateY(-{up}px);opacity:0}}"
               f"100%{{transform:translateY(0);opacity:1}}}}")
    css.append(f".flame{{opacity:0;animation:v-flame {period}s steps(1) infinite}}"
               f"@keyframes v-flame{{0%{{opacity:0}}{pct(launch - 0.3)}{{opacity:1}}{pct(lift_end)}{{opacity:0}}}}")

    title = "Jesús Nicolás Pachón Suárez · Cofundador y COO de Magnor · De la idea a producción"
    return ba.svg(W, H, title, "".join(out), "".join(css))
