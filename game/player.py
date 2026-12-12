"""Player movement: walking on the sphere, swimming, jumping and flying."""
import numpy as np

GRAVITY = 22.0
WALK_SPEED = 7.0
SWIM_SPEED = 4.0
RUN_MULTIPLIER = 1.6
FLY_SPEED = 16.0
JUMP_SPEED = 8.5
MAX_ALTITUDE = 1200.0


def _unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else np.array([0.0, 1.0, 0.0])


class Player:
    def __init__(self, planet, start_dir=None):
        self.planet = planet
        direction = _unit(np.asarray(start_dir if start_dir is not None else [0.0, 1.0, 0.3],
                                     dtype=np.float64))
        self.position = direction * planet.height_at(direction)
        self.up = direction
        self.forward = _unit(np.cross(direction, np.array([0.0, 1.0, 0.0])))
        if np.linalg.norm(self.forward) < 1e-6:
            self.forward = np.array([1.0, 0.0, 0.0])
        self.pitch = 0.0
        self.vertical_speed = 0.0
        self.flying = False
        self.on_ground = True
        self.in_water = False
        self.yaw_basis_a = self.up.copy()
        self.yaw_basis_b = _unit(np.cross(self.forward, self.up))

    # ---- look ----------------------------------------------------------
    def look(self, dx, dy, sensitivity=0.0045):
        self.forward = self.forward * np.cos(-dx * sensitivity) + \
            np.cross(self.up, self.forward) * np.sin(-dx * sensitivity)
        self.forward = _unit(self.forward - self.up * np.dot(self.forward, self.up))
        self.pitch = float(np.clip(self.pitch - dy * sensitivity, -1.5, 1.5))

    def look_direction(self):
        flat = self.forward * np.cos(self.pitch)
        return _unit(flat + self.up * np.sin(self.pitch))

    # ---- movement ------------------------------------------------------
    def toggle_fly(self):
        self.flying = not self.flying
        self.vertical_speed = 0.0

    def update(self, dt, move_x, move_z, up_input, running=False):
        dt = min(dt, 0.05)
        self.up = _unit(self.position)
        right = _unit(np.cross(self.forward, self.up))

        length = float(np.hypot(move_x, move_z))
        if length > 1.0:
            move_x, move_z = move_x / length, move_z / length

        altitude = np.linalg.norm(self.position) - self.planet.radius

        if self.flying:
            speed = FLY_SPEED + max(0.0, altitude) * 0.9
            self.position = (self.position
                             + self.forward * move_z * speed * dt
                             + right * move_x * speed * dt
                             + self.up * up_input * speed * 0.8 * dt)
            ground = self.planet.height_at(_unit(self.position))
            if np.linalg.norm(self.position) < ground:
                self.position = _unit(self.position) * ground
            if np.linalg.norm(self.position) > self.planet.radius + MAX_ALTITUDE:
                self.position = _unit(self.position) * (self.planet.radius + MAX_ALTITUDE)
            self.on_ground = False
            self.in_water = False
            return

        speed = (SWIM_SPEED if self.in_water else WALK_SPEED) * (RUN_MULTIPLIER if running else 1.0)
        self.position = self.position + self.forward * move_z * speed * dt + right * move_x * speed * dt

        direction = _unit(self.position)
        radius = np.linalg.norm(self.position)
        self.vertical_speed -= GRAVITY * dt
        radius += self.vertical_speed * dt

        ground = self.planet.height_at(direction)
        self.in_water = ground < self.planet.radius + 0.2

        if radius <= ground:
            radius = ground
            self.vertical_speed = 0.0
            self.on_ground = True
            if up_input > 0:
                self.vertical_speed = JUMP_SPEED
                self.on_ground = False
        else:
            self.on_ground = False

        self.position = direction * radius

    def eye(self):
        return self.position + self.up * 1.6

    def altitude(self):
        return float(np.linalg.norm(self.position) - self.planet.height_at(_unit(self.position)))
