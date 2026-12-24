"""Convierte el fondo nocturno del banner en pixel art nativo (una sola vez).

    python scripts/tools/make_banner_noche.py <imagen.png>

Lleva la imagen a 400 x 169, limita la paleta, borra las estrellas que quedarían
bajo el texto y coloca el cohete (rocket.png, ya existente) en su plataforma.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from pixelize import build_palette, load, quantize, sample

OUT = Path(__file__).resolve().parents[2] / "assets" / "pixel"
W, H, COLORS = 400, 169, 64
# zonas de texto (x0, y0, x1, y1): etiqueta, nombre y rol
TEXT_ZONES = [(14, 14, 226, 25), (14, 26, 312, 48), (14, 49, 170, 63)]
ROCKET_POS = (352, 108)  # sobre la plataforma, a la izquierda de la torre


def main(path: str) -> None:
    img = load(path)
    colors, _ = sample(img, None, img.shape[1] / W, 0, 0)
    colors = np.pad(colors, ((0, H - colors.shape[0]), (0, W - colors.shape[1]), (0, 0)), mode="edge")
    lum = colors.sum(axis=2)
    med = np.stack([ndimage.median_filter(colors[..., c], size=5) for c in range(3)], axis=-1)
    for x0, y0, x1, y1 in TEXT_ZONES:  # solo puntos brillantes aislados
        zone = np.zeros(lum.shape, bool)
        zone[y0:y1, x0:x1] = True
        star = zone & (lum > med.sum(axis=2) + 60)
        star = ndimage.binary_dilation(star) & zone
        colors[star] = med[star]
    colors = quantize(colors, build_palette([colors], COLORS)).astype(np.uint8)
    Image.fromarray(colors, "RGB").quantize(COLORS).save(OUT / "bg-bogota.png", optimize=True)
    (OUT / "rocket.txt").write_text("%d %d\n" % ROCKET_POS, encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
