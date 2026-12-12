"""Pure-Python fallback for the native core.

Same maths as cpp/globecore.cpp, vectorised with numpy. The game uses this
whenever the native library is missing, so the app still runs.
"""
import numpy as np

RADIUS = 60.0


def _hash01(ix, iy, iz):
    """Vectorised integer hash -> float in [0, 1)."""
    h = (ix.astype(np.int64) * 374761393
         + iy.astype(np.int64) * 668265263
         + iz.astype(np.int64) * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0x00FFFFFF).astype(np.float64) / 16777215.0


def _smooth(t):
    return t * t * (3.0 - 2.0 * t)


def value_noise(points):
    """Value noise for an (N, 3) array of points."""
    p = np.asarray(points, dtype=np.float64)
    base = np.floor(p)
    f = p - base
    xi = base[:, 0].astype(np.int64)
    yi = base[:, 1].astype(np.int64)
    zi = base[:, 2].astype(np.int64)
    u, v, w = _smooth(f[:, 0]), _smooth(f[:, 1]), _smooth(f[:, 2])

    def corner(dx, dy, dz):
        return _hash01(xi + dx, yi + dy, zi + dz)

    x00 = corner(0, 0, 0) + (corner(1, 0, 0) - corner(0, 0, 0)) * u
    x10 = corner(0, 1, 0) + (corner(1, 1, 0) - corner(0, 1, 0)) * u
    x01 = corner(0, 0, 1) + (corner(1, 0, 1) - corner(0, 0, 1)) * u
    x11 = corner(0, 1, 1) + (corner(1, 1, 1) - corner(0, 1, 1)) * u
    y0 = x00 + (x10 - x00) * v
    y1 = x01 + (x11 - x01) * v
    return y0 + (y1 - y0) * w


def fbm(points, octaves=4):
    p = np.asarray(points, dtype=np.float64)
    total = np.zeros(len(p))
    amplitude = 0.5
    norm = 0.0
    freq = 1.0
    for _ in range(octaves):
        total += amplitude * value_noise(p * freq)
        norm += amplitude
        freq *= 2.0
        amplitude *= 0.5
    return total / norm if norm else total


def height(dirs, radius=RADIUS):
    """Terrain radius for unit directions, shape (N, 3) -> (N,)."""
    d = np.asarray(dirs, dtype=np.float64)
    d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)

    continents = fbm(d * 1.7, 4)
    detail = fbm(d * 5.3 + np.array([11.0, 0.0, 0.0]), 3)
    ridges = fbm(d * 11.0 - np.array([4.0, 0.0, 0.0]), 2)

    h = (continents - 0.5) * 2.0 * 22.0
    h += (detail - 0.5) * 7.0
    h += (ridges - 0.5) * 3.0
    h = np.where(h < 0.0, h * 1.6, h)
    return radius + h


def icosphere(detail=3):
    """Triangle soup for a unit icosphere: array of shape (T, 3, 3)."""
    t = (1.0 + 5.0 ** 0.5) / 2.0
    verts = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0),
             (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
             (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    verts = [np.array(v, dtype=np.float64) / np.linalg.norm(v) for v in verts]

    faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11),
             (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8),
             (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9),
             (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]

    for _ in range(max(0, detail)):
        cache = {}

        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key in cache:
                return cache[key]
            point = verts[a] + verts[b]
            point = point / np.linalg.norm(point)
            verts.append(point)
            cache[key] = len(verts) - 1
            return cache[key]

        next_faces = []
        for a, b, c in faces:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            next_faces += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        faces = next_faces

    points = np.array(verts, dtype=np.float64)
    indices = np.array(faces, dtype=np.int32)
    return points[indices]
