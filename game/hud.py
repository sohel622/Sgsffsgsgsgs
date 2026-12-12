"""On-screen controls: joystick, action buttons and the tool bar."""
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.uix.label import Label
from kivy.uix.widget import Widget


class Joystick(Widget):
    """Left thumb stick. Reports a vector in -1..1 on both axes."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.vector = (0.0, 0.0)
        self._touch = None
        self.size_hint = (None, None)
        self.size = (140, 140)
        with self.canvas:
            Color(1, 1, 1, 0.18)
            self._base = Ellipse(pos=self.pos, size=self.size)
            Color(1, 1, 1, 0.35)
            self._ring = Line(circle=(self.center_x, self.center_y, 62), width=2)
            Color(1, 1, 1, 0.65)
            self._knob = Ellipse(pos=self.pos, size=(56, 56))
        self.bind(pos=self._sync, size=self._sync)

    def _sync(self, *_):
        self._base.pos = self.pos
        self._base.size = self.size
        self._ring.circle = (self.center_x, self.center_y, min(self.width, self.height) * 0.45)
        self._place_knob(*self.vector)

    def _place_knob(self, vx, vy):
        radius = min(self.width, self.height) * 0.34
        cx = self.center_x + vx * radius
        cy = self.center_y + vy * radius
        self._knob.pos = (cx - 28, cy - 28)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos) and self._touch is None:
            self._touch = touch
            touch.grab(self)
            self._update_from(touch)
            return True
        return False

    def on_touch_move(self, touch):
        if touch is self._touch:
            self._update_from(touch)
            return True
        return False

    def on_touch_up(self, touch):
        if touch is self._touch:
            touch.ungrab(self)
            self._touch = None
            self.vector = (0.0, 0.0)
            self._place_knob(0.0, 0.0)
            return True
        return False

    def _update_from(self, touch):
        radius = min(self.width, self.height) * 0.5
        vx = (touch.x - self.center_x) / radius
        vy = (touch.y - self.center_y) / radius
        length = (vx * vx + vy * vy) ** 0.5
        if length > 1.0:
            vx, vy = vx / length, vy / length
        self.vector = (vx, vy)
        self._place_knob(vx, vy)


class RoundButton(Widget):
    """A circular button with a glyph."""

    def __init__(self, glyph="", callback=None, diameter=64,
                 tint=(0.25, 0.45, 0.85, 0.75), **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.size = (diameter, diameter)
        self.callback = callback
        self.pressed = False
        with self.canvas:
            Color(*tint)
            self._bg = Ellipse(pos=self.pos, size=self.size)
        self.label = Label(text=glyph, font_size=diameter * 0.4, bold=True,
                           size=self.size, pos=self.pos)
        self.bind(pos=self._sync, size=self._sync)
        self._sync()

    def _sync(self, *_):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self.label.pos = self.pos
        self.label.size = self.size

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            self.pressed = True
            if self.callback:
                self.callback(True)
            return True
        return False

    def on_touch_up(self, touch):
        if self.pressed:
            self.pressed = False
            if self.callback:
                self.callback(False)
            return True
        return False


class ToolBar(Widget):
    """The six tools from the original game."""

    TOOLS = ["W", "S", "G", "P", "M", "B"]

    def __init__(self, on_select=None, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.size = (len(self.TOOLS) * 56, 56)
        self.on_select = on_select
        self.selected = 0
        self._cells = []
        with self.canvas:
            for _ in self.TOOLS:
                Color(0, 0, 0, 0.45)
                self._cells.append(Rectangle(pos=self.pos, size=(52, 52)))
            Color(1, 0.84, 0.29, 1)
            self._mark = Line(rectangle=(0, 0, 52, 52), width=2)
        self._labels = [
            Label(text=glyph, font_size=20, bold=True, size=(52, 52), pos=self.pos)
            for glyph in self.TOOLS
        ]
        self.bind(pos=self._sync)
        self._sync()

    def _sync(self, *_):
        for index, cell in enumerate(self._cells):
            cell.pos = (self.x + index * 56, self.y)
            cell.size = (52, 52)
            self._labels[index].pos = cell.pos
            self._labels[index].size = (52, 52)
        self._mark.rectangle = (self.x + self.selected * 56, self.y, 52, 52)

    def select(self, index):
        self.selected = max(0, min(len(self.TOOLS) - 1, index))
        self._sync()
        if self.on_select:
            self.on_select(self.selected)

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        index = int((touch.x - self.x) // 56)
        if 0 <= index < len(self.TOOLS):
            self.select(index)
            return True
        return False
