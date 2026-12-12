# Globe Craft (Python + C++)

A port of the browser game **গ্লোব ক্র্যাফট**: a small round planet you walk on,
swim around, fly off into space, and build on with free-form triangle panels of
wood, stone and glass.

- **Python** — Kivy app, game logic, input, HUD, drawing.
- **C++** — terrain noise, heightfield and icosphere generation (`cpp/globecore.cpp`),
  compiled with the Android NDK and loaded through `ctypes`. If the library is
  missing, the same maths runs in pure numpy (`game/core_py.py`), so the app
  always starts.

Full screen, locked to landscape.

## Controls

| Control | Action |
|---------|--------|
| Left joystick | Walk / swim / fly |
| Drag anywhere else | Look around |
| **P** (right) | Place: three taps make one triangle |
| **F** | Toggle flying |
| **^ / v** | Rise / sink while flying |
| Tool bar (top) | W wood · S stone · G glass · P pick · M mountain · B broom |

Pick and mountain edit the terrain; broom removes the nearest placed triangle.

## Project layout

```
main.py                  Kivy app, game loop, HUD wiring
game/core_py.py          noise, heightfield, icosphere in numpy
game/core.py             ctypes bridge to libglobecore.so, with fallback
game/world.py            planet mesh, colours, brush edits, placed triangles
game/player.py           walking, gravity, swimming, flying, look
game/render.py           perspective projection and painter's-algorithm drawing
game/hud.py              joystick, round buttons, tool bar
cpp/globecore.cpp        native core (C ABI)
tools/build_native.sh    NDK cross-compile script
tests/                   pytest suite for the maths and physics
```

## Build the APK with GitHub Actions

1. Open the **Actions** tab → **Build Android APK** → **Run workflow**.
2. The job compiles the C++ core for `arm64-v8a` and `armeabi-v7a`, then runs
   Buildozer.
3. When it finishes, download **globecraft-apk** from *Artifacts* and install the
   `.apk` on the phone (allow unknown sources; it is a debug-signed build).

First build takes a long time (Buildozer downloads the SDK/NDK and builds Python
for Android). Later builds reuse the cache.

## Run on a desktop

```bash
pip install kivy numpy
python main.py
```

Build the native core for the desktop too (optional):

```bash
g++ -std=c++17 -O2 -fPIC -shared -o libs/libglobecore.so cpp/globecore.cpp
```

## Tests

```bash
pip install pytest numpy
pytest -q
```
