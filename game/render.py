"""Drawing the 3D scene with Kivy canvas instructions.

Kivy's own 3D pipeline needs a texture and a shader setup that behaves
differently across GL backends, so the scene is projected here with numpy and
painted back-to-front as flat triangles. For a low-poly planet that is fast
enough and looks the same on desktop and on the phone.
"""
import numpy as np
from kivy.graphics import Color, Triangle

FOV = 72.0
NEAR = 0.25


def _normalize(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


class Camera:
    def __init__(self, eye, forward, up):
        self.eye = np.asarray(eye, dtype=np.float64)
        self.forward = _normalize(np.asarray(forward, dtype=np.float64))
        self.up = _normalize(np.asarray(up, dtype=np.float64))
        self.right = _normalize(np.cross(self.forward, self.up))
        self.up = _normalize(np.cross(self.right, self.forward))


class Renderer:
    """Projects triangles and writes them into a Kivy canvas."""

    def __init__(self, canvas):
        self.canvas = canvas
        self.drawn = 0
        self.frame_time = 0.0

    def draw(self, camera, triangles, colors, width, height, alpha=None):
        if len(triangles) == 0:
            self.canvas.clear()
            return

        tris = np.asarray(triangles, dtype=np.float64)
        colors = np.asarray(colors, dtype=np.float64)

        # Camera space.
        relative = tris - camera.eye
        basis = np.stack([camera.right, camera.up, -camera.forward])
        cam = relative @ basis.T
        depth = -cam[:, :, 2]

        # Nothing is dropped here: clamping the depth keeps the triangles that
        # reach behind the camera, and the painter's sort below puts the near
        # ones on top of the far side of the planet.
        z = np.maximum(-cam[:, :, 2], 0.5)
        cam[:, :, 2] = -z
        colors = np.asarray(colors, dtype=np.float64)

        # No backface culling: the planet is only a few hundred faces and the
        # painter's sort below already draws the near side last.
        normals = np.cross(tris[:, 1] - tris[:, 0],
                           tris[:, 2] - tris[:, 0])
        if len(cam) == 0:
            self.canvas.clear()
            return

        # Simple lambert so the low-poly faces read as solid shapes.
        normals = normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
        sun = _normalize(np.array([0.6, 0.75, 0.3]))
        shade = np.clip(0.45 + 0.55 * np.abs(normals @ sun), 0.0, 1.0)
        shaded = np.clip(colors * shade[:, None], 0.0, 1.0)

        # Perspective projection to screen space.
        scale = 1.0 / np.tan(np.radians(FOV) * 0.5)
        aspect = width / float(height) if height else 1.0
        z = -cam[:, :, 2]
        px = (cam[:, :, 0] * scale / aspect) / z
        py = (cam[:, :, 1] * scale) / z
        sx = (px * 0.5 + 0.5) * width
        sy = (0.5 - py * 0.5) * height

        margin = 80.0
        # Keep triangles that touch the screen, then clamp their corners: a
        # triangle that reaches to the near plane projects far outside the
        # window, and clamping lets it still cover the ground it should.
        on_screen = ((sx.max(axis=1) > -margin) & (sx.min(axis=1) < width + margin) &
                     (sy.max(axis=1) > -margin) & (sy.min(axis=1) < height + margin))
        sx = np.clip(sx, -width, 2.0 * width)
        sy = np.clip(sy, -height, 2.0 * height)
        if on_screen.any():
            sx, sy, shaded, depth = sx[on_screen], sy[on_screen], shaded[on_screen], depth[on_screen]
        else:
            self.canvas.clear()
            return

        order = np.argsort(-depth.mean(axis=1))
        sx, sy, shaded = sx[order], sy[order], shaded[order]

        self.canvas.clear()
        last = None
        with self.canvas:
            for index in range(len(sx)):
                r, g, b = shaded[index]
                key = (round(float(r), 2), round(float(g), 2), round(float(b), 2))
                if key != last:
                    Color(float(r), float(g), float(b), 1.0 if alpha is None else alpha)
                    last = key
                Triangle(points=[
                    float(sx[index][0]), float(sy[index][0]),
                    float(sx[index][1]), float(sy[index][1]),
                    float(sx[index][2]), float(sy[index][2]),
                ])
        self.drawn = len(sx)
