"""Bridge to the C++ core, with a pure-Python fallback.

The native library is optional: if libglobecore.so is missing or cannot be
loaded, the game quietly uses game.core_py instead.
"""
import ctypes
import os
import sys

import numpy as np

from . import core_py

LIB_NAME = "libglobecore.so"
_search_dirs = []


def _candidate_paths():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    paths = []
    for directory in (
        os.environ.get("GLOBECRAFT_LIB_DIR"),
        os.path.join(here, "libs"),
        os.path.join(here, "native"),
        here,
    ):
        if directory:
            paths.append(os.path.join(directory, LIB_NAME))
    # On Android the linker finds bundled libraries by bare name.
    paths.append(LIB_NAME)
    return paths


def _load():
    for path in _candidate_paths():
        if path != LIB_NAME and not os.path.exists(path):
            continue
        try:
            lib = ctypes.CDLL(path)
        except OSError:
            continue
        lib.gc_version.restype = ctypes.c_int
        lib.gc_fbm.argtypes = [ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_int]
        lib.gc_fbm.restype = ctypes.c_float
        lib.gc_height.argtypes = [ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float]
        lib.gc_height.restype = ctypes.c_float
        lib.gc_heights.argtypes = [
            ctypes.POINTER(ctypes.c_float), ctypes.c_int, ctypes.c_float,
            ctypes.POINTER(ctypes.c_float),
        ]
        lib.gc_heights.restype = ctypes.c_int
        lib.gc_icosphere.argtypes = [
            ctypes.c_int, ctypes.POINTER(ctypes.c_float), ctypes.c_int,
        ]
        lib.gc_icosphere.restype = ctypes.c_int
        return lib
    return None


_LIB = _load()
USING_NATIVE = _LIB is not None


def backend_name():
    if _LIB is None:
        return "python"
    try:
        return "native %d" % _LIB.gc_version()
    except Exception:
        return "native"


def heights(dirs, radius):
    """Terrain radius for each row of a (N, 3) direction array."""
    d = np.ascontiguousarray(np.asarray(dirs, dtype=np.float32))
    if _LIB is None:
        return core_py.height(d.astype(np.float64), radius).astype(np.float32)
    count = d.shape[0]
    flat = np.ascontiguousarray(d.reshape(-1), dtype=np.float32)
    out = np.empty(count, dtype=np.float32)
    _LIB.gc_heights(
        flat.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        ctypes.c_int(count),
        ctypes.c_float(radius),
        out.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
    )
    return out


def height_one(direction, radius):
    x, y, z = (float(v) for v in direction)
    if _LIB is None:
        return float(core_py.height(np.array([[x, y, z]]), radius)[0])
    return float(_LIB.gc_height(ctypes.c_float(x), ctypes.c_float(y),
                                ctypes.c_float(z), ctypes.c_float(radius)))


def icosphere(detail):
    """Triangle soup (T, 3, 3) for a unit icosphere."""
    if _LIB is None:
        return core_py.icosphere(detail)
    max_floats = 9 * 20 * (4 ** max(0, detail))
    buffer = np.zeros(max_floats, dtype=np.float32)
    written = _LIB.gc_icosphere(
        ctypes.c_int(detail),
        buffer.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        ctypes.c_int(max_floats),
    )
    if written <= 0:
        return core_py.icosphere(detail)
    return buffer[:written].reshape(-1, 3, 3).astype(np.float64)


def fbm(points, octaves=4):
    if _LIB is None:
        return core_py.fbm(points, octaves)
    p = np.asarray(points, dtype=np.float32).reshape(-1, 3)
    out = np.array(
        [_LIB.gc_fbm(ctypes.c_float(a), ctypes.c_float(b), ctypes.c_float(c),
                     ctypes.c_int(octaves)) for a, b, c in p],
        dtype=np.float64,
    )
    return out
