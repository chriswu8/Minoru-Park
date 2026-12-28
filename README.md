# Minoru Park

A walkable 3D recreation of Minoru Park in Richmond, British Columbia, on a sunny late-May day after the 2023 lake renewal. Explore it as a Godot game, or inside Blender itself.

![The chapel and its garden](docs/chapel.jpg)

| | |
|---|---|
| ![Bridge to the island](docs/bridge.jpg) | ![Boardwalk by the lake](docs/boardwalk.jpg) |
| ![Canada geese grazing](docs/geese.jpg) | ![Running across the oval](docs/walking.jpg) |

Paths, lakes, bridges, buildings, courts and most tree positions come from OpenStreetMap. Python scripts turn that data into the park: the ground, landmarks, trees, the visitor and the geese are all modelled in code.

## Walk around

Made and tested on Windows 11 with Godot 4.8 and Blender 5.3.

```powershell
git clone https://github.com/chriswu8/Minoru-Park.git
```

**As a game** (smoothest and best looking). Install Godot, then double-click `Play Minoru Park.bat`. The first start prepares the pictures and models, which can take a few minutes.

```powershell
winget install GodotEngine.GodotEngine
```

**Inside Blender.** Install Blender 5, then double-click `Walk Minoru Park in Blender.bat`. The first start builds the park, which takes about two minutes.

```powershell
winget install BlenderFoundation.Blender
```

| Key | Action |
|---|---|
| W A S D, mouse | Walk, look |
| Shift, Space | Run (or swim faster), hop |
| Mouse wheel | Move the camera closer or further |
| V | See through the visitor's eyes, or from behind |
| M | Map and quick travel (game only) |
| Esc | Menu (game), or stop walking (Blender) |

If the picture is not smooth, the game lowers its drawing resolution by itself after a few seconds.

## What is in it

- The lakes, boardwalk and bridges, the chapel and its garden, the library, theatre, arenas, sports fields and playground
- The Centre for Active Living, open to walk through: lobby and bistro, two 25 m pools, leisure and hot pools, saunas, fitness centre, studio and seniors lounge, with people swimming, cycling, rowing, lifting and stretching. Step into a pool to swim. The features are the centre's own; the room layout is imagined
- Canada geese that graze, stroll, preen, sleep, swim and feed, and move aside when you come close
- Other people out for a walk, and a map for jumping between 17 places

## What is not exact

Heights are estimated, because the site is almost flat. Building interiors are not modelled, the wider city is plain blocks, and tree species are approximate. Parked cars, lamps, some benches and planting are placed by rule, not surveyed. The totem pole by the library is a plain post, because the real carving belongs to its makers.

## How it is organised

| Folder | Contents |
|---|---|
| `game/` | The Godot project: scripts, shaders, assets and the finished park |
| `blender/` | Scripts that build the park, its trees, the visitor and the geese |
| `blender/map/` | The OpenStreetMap data and the drawing of the in-game map |
| `tools/` | The build and test command, and shared modelling code |

## Changing the park

`blender/heroes.py` holds the landmarks, `centre.py` the inside of the Centre for Active Living, `props.py` the furniture and `geese.py` the places geese use. In Git Bash:

```bash
bash tools/park.sh build game blend   # rebuild both versions
bash tools/park.sh import             # hand the result to Godot
bash tools/park.sh check              # walk every path and test everything that needs no window
```

A build overwrites `blender/minoru-park.blend`, so save your own edits under another name. That file is about 144 MB and is generated, so it is not in this repository.

## Credits

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the ODbL. Photo-scanned surfaces and the sky are from [Poly Haven](https://polyhaven.com), CC0. See [CREDITS.md](CREDITS.md).

This is an independent project, not affiliated with the City of Richmond.
