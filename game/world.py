"""The planet: terrain mesh, colours, terrain edits and placed triangles."""
import numpy as np

from . import core

RADIUS = 60.0
SEA_LEVEL = RADIUS
DETAIL = 3

SAND = np.array([0.82, 0.75, 0.50])
GRASS = np.array([0.24, 0.52, 0.18])
ROCK = np.array([0.56, 0.46, 0.33])
SNOW = np.array([0.95, 0.97, 1.00])
DIRT = np.array([0.34, 0.27, 0.17])
WATER = np.array([0.06, 0.32, 0.62])

MATERIALS = {
    "wood": np.array([0.62, 0.42, 0.22]),
    "stone": np.array([0.62, 0.62, 0.63]),
    "glass": np.array([0.75, 0.90, 1.00]),
}


class Planet:
    """Sphere of triangles with a heightfield on top."""

    def __init__(self, detail=DETAIL, radius=RADIUS):
        self.radius = radius
        self.detail = detail
        self.tris = core.icosphere(detail)              # (T, 3, 3) unit sphere
        self.dirs = self.tris / np.linalg.norm(self.tris, axis=2, keepdims=True)
        self.face_dirs = self.dirs.mean(axis=1)
        self.face_dirs /= np.linalg.norm(self.face_dirs, axis=1, keepdims=True)
        self.heights = core.heights(self.face_dirs, radius)
        self.tris = self.tris * self.heights[:, None, None]
        self.colors = self._colors()
        self.edits = 0

    # ---- terrain -------------------------------------------------------
    def _colors(self):
        elevation = self.heights - self.radius
        normals = np.cross(self.tris[:, 1] - self.tris[:, 0],
                           self.tris[:, 2] - self.tris[:, 0])
        lengths = np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
        normals = normals / lengths
        slope = 1.0 - np.abs(np.sum(normals * self.face_dirs, axis=1))

        colors = np.empty((len(self.tris), 3))
        colors[:] = GRASS
        colors[elevation < 1.5] = SAND
        colors[elevation > 16.0] = ROCK
        colors[elevation > 26.0] = SNOW
        colors[elevation < 0.0] = ROCK * 0.7

        steep = (slope > 0.35) & (elevation > 1.5) & (elevation < 26.0)
        colors[steep] = ROCK

        # A little per-face variation so the surface does not look flat.
        jitter = (core.fbm(self.face_dirs * 9.0, 2) - 0.5) * 0.12
        colors = np.clip(colors + jitter[:, None], 0.0, 1.0)
        return colors

    def height_at(self, direction):
        """Terrain radius straight under a direction."""
        d = np.asarray(direction, dtype=np.float64)
        d = d / max(np.linalg.norm(d), 1e-9)
        return core.height_one(d, self.radius)

    def is_water(self, direction):
        return self.height_at(direction) < SEA_LEVEL + 0.2

    def brush(self, point, amount, strength=3.5):
        """Raise (amount > 0) or dig (amount < 0) the terrain near a point."""
        p = np.asarray(point, dtype=np.float64)
        length = np.linalg.norm(p)
        if length < 1e-9:
            return False
        # Angular distance on the sphere, so raising and then digging the same
        # spot always hits the same faces (3D distance drifts as they move).
        direction = p / length
        cosine = np.clip(self.face_dirs @ direction, -1.0, 1.0)
        distance = self.radius * np.arccos(cosine)
        near = distance < strength
        if not near.any():
            return False
        weight = (1.0 - distance[near] / strength) ** 2
        self.heights[near] = np.clip(
            self.heights[near] + amount * weight,
            self.radius - 20.0,
            self.radius + 45.0,
        )
        self.tris[near] = self.dirs[near] * self.heights[near][:, None]
        self.colors[near] = np.clip(
            self.colors[near] + (DIRT - self.colors[near]) * (weight * 0.5)[:, None],
            0.0, 1.0,
        )
        self.edits += 1
        return True

    def water_tris(self):
        """Sea triangles: a slightly larger sphere, kept only where the
        terrain below is under the water line."""
        tris = core.icosphere(2) * (self.radius + 0.15)
        dirs = tris.mean(axis=1)
        dirs /= np.maximum(np.linalg.norm(dirs, axis=1, keepdims=True), 1e-9)
        below = core.heights(dirs, self.radius) < SEA_LEVEL
        return tris[below]


class Buildings:
    """Triangles the player places from three points."""

    def __init__(self):
        self.items = []          # list of (3x3 points, material name)

    def add(self, points, material):
        points = np.asarray(points, dtype=np.float64)
        edge = points[1] - points[0]
        normal = np.cross(edge, points[2] - points[0])
        if np.linalg.norm(normal) < 0.05:
            return False
        self.items.append((points, material))
        return True

    def clear(self):
        self.items.clear()

    def nearest_triangle(self, point, max_distance=6.0):
        if not self.items:
            return None
        best, best_distance = None, max_distance
        for points, _material in self.items:
            centre = points.mean(axis=0)
            distance = float(np.linalg.norm(centre - point))
            if distance < best_distance:
                best, best_distance = (points, _material), distance
        return best

    def remove_nearest(self, point, max_distance=6.0):
        best_index, best_distance = None, max_distance
        for index, (points, _material) in enumerate(self.items):
            distance = float(np.linalg.norm(points.mean(axis=0) - point))
            if distance < best_distance:
                best_index, best_distance = index, distance
        if best_index is None:
            return False
        self.items.pop(best_index)
        return True
