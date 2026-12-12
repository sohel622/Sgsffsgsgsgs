"""Globe Craft — Kivy app: planet, player, building tools and HUD."""
import numpy as np
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.uix.label import Label
from kivy.uix.widget import Widget

from game import core
from game.hud import Joystick, RoundButton, ToolBar
from game.player import Player
from game.render import Camera, Renderer
from game.world import MATERIALS, SEA_LEVEL, WATER, Buildings, Planet

TOOL_WOOD, TOOL_STONE, TOOL_GLASS = 0, 1, 2
TOOL_PICK, TOOL_MOUNTAIN, TOOL_BROOM = 3, 4, 5
TOOL_NAMES = ["wood", "stone", "glass", "pick", "mountain", "broom"]


class GameWidget(Widget):
    """Owns the world, the player and the drawing."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.planet = Planet()
        self.buildings = Buildings()
        self.player = Player(self.planet)
        self.renderer = Renderer(self.canvas)
        self.tool = TOOL_WOOD
        self.pending = []
        self.fly_up = 0.0
        self.look_touch = None
        self.last_touch = None
        self.status = ""

        with self.canvas.before:
            Color(0.02, 0.04, 0.09, 1)
            self._sky = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self._sync_bg, size=self._sync_bg)

        self.hud = Widget(size_hint=(None, None))
        self.joystick = Joystick()
        self.toolbar = ToolBar(on_select=self._select_tool)
        self.button_place = RoundButton("P", self._on_place, diameter=76,
                                        tint=(1.0, 0.84, 0.29, 0.55))
        self.button_fly = RoundButton("F", self._on_fly, diameter=64,
                                      tint=(0.31, 0.76, 0.97, 0.55))
        self.button_up = RoundButton("^", self._on_up, diameter=56)
        self.button_down = RoundButton("v", self._on_down, diameter=56)
        self.info = Label(text="", font_size=14, halign="left", valign="top",
                          size_hint=(None, None), size=(320, 90))
        self.crosshair = Label(text="+", font_size=20, size_hint=(None, None), size=(20, 20))
        for child in (self.toolbar, self.joystick, self.button_place, self.button_fly,
                      self.button_up, self.button_down, self.info, self.crosshair):
            self.hud.add_widget(child)

        self.bind(size=self.layout_hud, pos=self.layout_hud)
        Clock.schedule_interval(self.update, 1.0 / 60.0)

    # ---- layout --------------------------------------------------------
    def _sync_bg(self, *_):
        self._sky.pos = self.pos
        self._sky.size = self.size

    def layout_hud(self, *_):
        w, h = self.size
        self.hud.size = (w, h)
        self.hud.pos = self.pos
        self.joystick.pos = (self.x + 24, self.y + 24)
        self.toolbar.pos = (self.x + w * 0.5 - self.toolbar.width * 0.5, self.y + h - 70)
        self.button_place.pos = (self.x + w - 100, self.y + 24)
        self.button_fly.pos = (self.x + w - 180, self.y + 96)
        self.button_up.pos = (self.x + w - 100, self.y + 116)
        self.button_down.pos = (self.x + w - 180, self.y + 24)
        self.info.pos = (self.x + 12, self.y + h - 96)
        self.crosshair.pos = (self.x + w * 0.5 - 10, self.y + h * 0.5 - 10)

    # ---- input ---------------------------------------------------------
    def _select_tool(self, index):
        self.tool = index
        self.pending = []

    def _on_place(self, pressed):
        if pressed:
            self.act(remove=False)

    def _on_fly(self, pressed):
        if pressed:
            self.player.toggle_fly()

    def _on_up(self, pressed):
        self.fly_up = 1.0 if pressed else 0.0

    def _on_down(self, pressed):
        self.fly_up = -1.0 if pressed else 0.0

    def on_touch_down(self, touch):
        if self.hud.dispatch("on_touch_down", touch):
            return True
        self.look_touch = touch
        touch.grab(self)
        self.last_touch = touch.pos
        return True

    def on_touch_move(self, touch):
        if self.hud.dispatch("on_touch_move", touch):
            return True
        if touch is self.look_touch and self.last_touch:
            dx = touch.x - self.last_touch[0]
            dy = touch.y - self.last_touch[1]
            self.player.look(dx, dy)
            self.last_touch = touch.pos
            return True
        return False

    def on_touch_up(self, touch):
        if self.hud.dispatch("on_touch_up", touch):
            return True
        if touch is self.look_touch:
            touch.ungrab(self)
            self.look_touch = None
            self.last_touch = None
            return True
        return False

    # ---- actions -------------------------------------------------------
    def aim(self):
        """Walk the view ray until it meets the terrain."""
        eye = self.player.eye()
        direction = self.player.look_direction()
        for step in np.arange(0.6, 14.0, 0.4):
            point = eye + direction * step
            radius = float(np.linalg.norm(point))
            if radius < self.planet.height_at(point / radius):
                return point
        return None

    def snap(self, point):
        for item in self.buildings.items:
            for vertex in item[0]:
                if np.linalg.norm(vertex - point) < 0.9:
                    return vertex.copy()
        return np.round(point * 2.0) / 2.0

    def act(self, remove=False):
        point = self.aim()
        if self.tool in (TOOL_PICK, TOOL_MOUNTAIN):
            if point is not None:
                self.planet.brush(point, -2.5 if self.tool == TOOL_PICK else 2.5)
            return
        if self.tool == TOOL_BROOM:
            if point is not None:
                self.buildings.remove_nearest(point)
            return
        if point is None:
            return
        vertex = self.snap(point)
        if any(np.linalg.norm(vertex - other) < 0.2 for other in self.pending):
            return
        self.pending.append(vertex)
        if len(self.pending) == 3:
            material = TOOL_NAMES[self.tool]
            self.buildings.add(self.pending, material)
            self.pending = []

    # ---- loop ----------------------------------------------------------
    def update(self, dt):
        vector = self.joystick.vector
        self.player.update(dt, vector[0], vector[1], self.fly_up)

        up = self.player.up
        camera = Camera(self.player.eye(), self.player.look_direction(), up)

        triangles = [self.planet.tris]
        colors = [self.planet.colors]

        water = self.planet.water_tris()
        water_dirs = water.mean(axis=1)
        water_dirs = water_dirs / np.linalg.norm(water_dirs, axis=1, keepdims=True)
        above = self.planet.heights < SEA_LEVEL
        # Only keep the sea triangles that cover low ground.
        water_visible = water[above] if above.any() else water[:0]
        if len(water_visible):
            triangles.append(water_visible)
            colors.append(np.tile(WATER, (len(water_visible), 1)))

        for points, material in self.buildings.items:
            triangles.append(points[None, :, :])
            colors.append(MATERIALS[material][None, :])

        self.renderer.draw(camera, np.concatenate(triangles), np.concatenate(colors),
                           self.width, self.height)

        altitude = self.player.altitude()
        self.info.text = ("alt %.0f m   %s   points %d/3   %d faces\n"
                          "backend %s" % (altitude,
                                          "flying" if self.player.flying else
                                          ("swimming" if self.player.in_water else "walking"),
                                          len(self.pending), self.renderer.drawn,
                                          core.backend_name()))


class GlobeCraftApp(App):
    title = "Globe Craft"

    def build(self):
        Window.clearcolor = (0.02, 0.04, 0.09, 1)
        root = Widget()
        self.game = GameWidget(size_hint=(1, 1))
        root.add_widget(self.game)
        return root

    def on_start(self):
        Window.fullscreen = "auto"


if __name__ == "__main__":
    GlobeCraftApp().run()
