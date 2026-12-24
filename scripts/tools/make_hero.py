"""Recorta hojas del personaje (fondo magenta, cuadrícula irregular) a sprites nativos.

En vez de suponer una celda fija, busca las líneas reales de la cuadrícula:
elige los cortes que pasan por más bordes de color, con celdas de 4 a 8 px. Los
cuadros de una hoja se alinean por la cabeza y comparten malla, así la cara es
idéntica en todos y no tiembla al animar.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage

from pixelize import load

OUTLINE = np.array([8, 14, 38])


def key(img: np.ndarray) -> np.ndarray:
    """Cuánto magenta puro hay en cada píxel (0 = figura, 1 = fondo)."""
    r, g, b = (img[..., i].astype(float) for i in range(3))
    return np.clip((np.minimum(r, b) - g) / 235, 0, 1)


def figures(img: np.ndarray, min_area: int = 5000) -> list[tuple[int, int, int, int]]:
    lab, _ = ndimage.label(key(img) < 0.5)
    sizes = np.bincount(lab.ravel())
    boxes = [(o[1].start, o[0].start, o[1].stop, o[0].stop)
             for i, o in enumerate(ndimage.find_objects(lab), 1) if sizes[i] > min_area]
    return sorted(boxes)


def cuts(energy: np.ndarray, lo: int = 4, hi: int = 8, target: float = 5.8) -> list[int]:
    """Cortes que maximizan la energía de borde con separaciones entre lo y hi."""
    n = len(energy)
    e = energy / (np.percentile(energy, 90) + 1e-9)
    e = np.minimum(e, 2.0) - e.mean()
    best, prev = np.full(n, -1e9), np.full(n, -1)
    best[:hi] = e[:hi]
    for i in range(lo, n):
        for d in range(lo, min(hi, i) + 1):
            v = best[i - d] + e[i] - 0.12 * (d - target) ** 2
            if v > best[i]:
                best[i], prev[i] = v, i - d
    i = n - hi + int(best[n - hi:].argmax())
    out = [i]
    while prev[i] >= 0:
        i = int(prev[i])
        out.append(i)
    return out[::-1]


def edge(img: np.ndarray, axis: int) -> np.ndarray:
    d = np.abs(np.diff(img.astype(float), axis=axis)).sum(axis=2)
    d = np.where(d > 40, np.minimum(d, 250), 0)
    return np.concatenate([[0], d.sum(axis=1 - axis)])


def cells(img: np.ndarray, xs: list[int], ys: list[int]) -> tuple[np.ndarray, np.ndarray]:
    k = key(img)
    h, w = len(ys) - 1, len(xs) - 1
    col, a = np.zeros((h, w, 3)), np.zeros((h, w), bool)
    for j in range(h):
        for i in range(w):
            s = (slice(ys[j] + 1, ys[j + 1] - 1), slice(xs[i] + 1, xs[i + 1] - 1))  # sin el borde mezclado
            kk, p = k[s].ravel(), img[s].reshape(-1, 3)
            full = k[ys[j]:ys[j + 1], xs[i]:xs[i + 1]]
            if (full < 0.5).mean() < 0.5:
                continue
            a[j, i] = True
            solid = p[kk < 0.15]
            col[j, i] = np.median(solid if len(solid) > 1 else p[kk <= np.median(kk)], axis=0)
    # celdas contaminadas de magenta: toman el color de contorno
    r, g, b = (col[..., i] for i in range(3))
    rim = a & ndimage.binary_dilation(~a, np.ones((3, 3)))
    bad = a & (np.minimum(r, b) - g > np.where(rim, 25, 60))
    col[bad] = OUTLINE
    return np.clip(col, 0, 255).astype(np.uint8), a


def head_shift(ref: np.ndarray, img: np.ndarray, r: int = 14) -> int:
    """Desplazamiento horizontal que mejor superpone dos cabezas."""
    c = [(np.abs(ref[:, r:-r].astype(int) - img[:, r + d:img.shape[1] - r + d].astype(int)).mean(), d) for d in range(-r, r + 1)]
    return min(c)[1]
