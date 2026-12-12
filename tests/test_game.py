"""Tests for the maths core and the player physics (no Kivy needed)."""
import numpy as np
import pytest

from game import core, core_py
from game.player import Player
from game.world import Buildings, Planet


def test_icosphere_shape_and_radius():
    tris = core_py.icosphere(2)
    assert tris.shape[1:] == (3, 3)
    assert len(tris) == 20 * 4 ** 2
    lengths = np.linalg.norm(tris, axis=2)
    assert np.allclose(lengths, 1.0, atol=1e-6)


def test_height_returns_radius_band():
    dirs = np.random.RandomState(0).normal(size=(200, 3))
    heights = core.heights(dirs, 60.0)
    assert heights.shape == (200,)
    assert np.all(heights > 60.0 - 40.0)
    assert np.all(heights < 60.0 + 40.0)


def test_native_and_python_agree():
    """The C++ core and the numpy fallback must produce the same terrain."""
    dirs = np.random.RandomState(7).normal(size=(50, 3))
    native = core.heights(dirs, 60.0)
    fallback = core_py.height(dirs, 60.0)
    assert np.allclose(native, fallback, atol=0.35)


def test_height_is_continuous():
    a = np.array([[0.0, 1.0, 0.0]])
    b = np.array([[0.001, 1.0, 0.0]])
    assert abs(float(core.heights(a, 60.0)[0]) - float(core.heights(b, 60.0)[0])) < 1.0


def test_planet_builds_mesh():
    planet = Planet(detail=1)
    assert len(planet.tris) == 20 * 4
    assert planet.colors.shape == (len(planet.tris), 3)
    assert np.all(planet.colors >= 0.0) and np.all(planet.colors <= 1.0)


def test_brush_raises_and_digs():
    planet = Planet(detail=2)
    point = planet.tris[0].mean(axis=0)
    index = 0
    before = float(planet.heights[index])

    assert planet.brush(point, 3.0)
    raised = float(planet.heights[index])
    assert raised > before

    assert planet.brush(point, -3.0)
    assert float(planet.heights[index]) < raised


def test_player_starts_on_the_surface():
    planet = Planet(detail=1)
    player = Player(planet)
    assert player.altitude() < 1.0
    assert abs(np.linalg.norm(player.up) - 1.0) < 1e-6


def test_player_falls_and_lands():
    planet = Planet(detail=1)
    player = Player(planet)
    player.position = player.up * (planet.radius + 30.0)
    for _ in range(400):
        player.update(1 / 60.0, 0.0, 0.0, 0.0)
    assert player.altitude() < 1.0
    assert player.on_ground


def test_player_walks_forward():
    planet = Planet(detail=1)
    player = Player(planet)
    start = player.position.copy()
    for _ in range(60):
        player.update(1 / 60.0, 0.0, 1.0, 0.0)
    assert np.linalg.norm(player.position - start) > 1.0


def test_look_keeps_forward_tangent():
    planet = Planet(detail=1)
    player = Player(planet)
    player.look(40, 25)
    assert abs(float(np.dot(player.forward, player.up))) < 1e-6
    assert -1.5 <= player.pitch <= 1.5


def test_building_needs_three_distinct_points():
    buildings = Buildings()
    points = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=float)
    assert buildings.add(points, "wood")
    assert len(buildings.items) == 1
    degenerate = np.array([[0, 0, 0], [1, 0, 0], [2, 0, 0]], dtype=float)
    assert not buildings.add(degenerate, "wood")
    assert len(buildings.items) == 1


def test_remove_nearest_building():
    buildings = Buildings()
    buildings.add(np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=float), "stone")
    assert buildings.remove_nearest(np.array([0.3, 0.3, 0.0]))
    assert buildings.items == []
