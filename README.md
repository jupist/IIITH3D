# IIIT Hyderabad, walkable

A first-person 3D model of the IIIT Hyderabad campus that runs in the browser. This is an unofficial student project, not made or endorsed by the institute.

## Run it

```bash
npm install
```

```bash
npm run dev -- --port 5273
```

Then open <http://localhost:5273>. `npm run build` writes a static site to `dist/` that any web server can host.

## Publish

The live copy is <https://iiith3d.vercel.app>. To update it:

```bash
npx vercel build --prod && npx vercel deploy --prebuilt --prod
```

## Controls

| Key | Action |
|---|---|
| W A S D, mouse | walk, look |
| Shift, Space, C | run, jump, crouch |
| Arrow keys | look around, for trackpads that switch off while a letter key is held |
| R | keep walking or pedalling, hands free |
| B | get on or off a bicycle |
| W S A D on the bicycle | pedal, brake, steer. Shift sprints, Space brakes hard, E rings the bell, V changes view |
| F | fly on or off |
| M | map, search and teleport |
| T | time of day |
| G | guided tour |
| P | save a photo |
| N, U | sound, hide the interface |

On a phone, the left thumb walks and the view turns with it; drag on the right to look around (Settings can switch the turning off). Gamepad controls are also there. Detail (Low, Medium, High) is under Settings.

## What is accurate and what is not

| Part | Based on |
|---|---|
| Positions of buildings, roads and courts | OpenStreetMap |
| Interiors of Himalaya, Vindhya and Nilgiri | Traced by hand from the floor plans, every block on every floor (six in Himalaya, three each in the others): walls, doors, stairs, lifts, floor openings, railings, room names, and the seating of the larger classrooms, labs, workspaces and the library. Furniture in the smaller rooms is chosen from the room's label |
| Himalaya's upper auditorium (205) | Rows, aisles and doors follow the plan; the height of each step and the stage end are estimates. The D block's fourth-floor mezzanine and the slide beside its atrium stairs are left out |
| Kohli Research Block entrance and court | Positions from the ground and first-floor drawings; steps, stone path in red soil, light well, screen, canopy and staircase modelled from photographs. Exact slab layout and planting are approximate, and the screen shows a made-up welcome text |
| Lab signs in Vindhya and the Kohli block | Lab names and rooms from the floor drawings, centre names from the institute's list of research centres. The door plates' blue and white follow the one plate visible in a campus photograph; the standing signboards in the Kohli block are designed without a photo |
| Door plates | `tools/door_rooms.py` works out which rooms each door opens into; doors that only join two corridors have no plate, except at the ends of the CSTAR and CCNSB corridors in Vindhya A3 |
| Himalaya's spiral and half-circle staircases, footbridge position | Floor drawings, checked against the satellite image. Railings and the spiral's roof are approximate. The rainbow lines on the spiral's drum are an original design in the spirit of its 2022 mural |
| Palash Nivas | Room outlines, numbers, stairs and porches from OpenStreetMap's indoor map. Doorway positions and furniture are assumed |
| Nilgiri's outside | After photographs: stone plinth, pointed verandah arches, open corner balconies and deep lettered porches. NILGIRI 1 is the end towards Vindhya and NILGIRI 3 the end towards the basketball court. Sizes are judged by eye |
| Dining hall, painted walls, signpost | Entrance, gate, signpost and walls follow photographs taken on the road between the football ground and the New Academic Block. The paintings on the walls by Kadamba, the New Academic Block and Parijaat show the same subjects in the same order as the photographs, redrawn from scratch; walls the photographs do not show carry original designs. The steel sheeting that stood there during construction is left out |
| Canteens | Vindhya canteen follows a photograph: a long open shed facing away from Vindhya. Its menu is made up. No photographs were found of the Juice, Chaat, BSB and David's canteens, so those are plain kiosks at their mapped places |
| Hostel fronts | Palash's courtyards, Bakul, Kadamba and Parijat follow photographs and satellite imagery; exact window counts and the roof pavilions' sizes are estimates |
| Black gate at Parijaat Nivas | On the lane beside Kadamba, just before it bends right; the gate's design is approximate |
| Navjeevan | The banyan and its ring path are in the mapped spot; the tree's shape is modelled without a photo, and the ring is drawn wider than on the map so it clears the trunk |
| Every other building | Exterior only |
| Façades with published photographs | Modelled by eye from about 170 photos |
| New Academic Block | Outline is real, the look is a guess |
| Hostels and quarters without photos | Outline is real, windows and colours are approximate |
| Auditorium seating and stage, porch numbers | Partly assumed |
| Terrain | Real relief from public elevation data (about 30 m detail, smoothed). Overall rises and road slopes are right, small steps and kerbs are not. The drop from the basketball court through the amphitheatre to Bakul Nivas (about 4 m) is laid out by hand from photos, satellite imagery, mapped steps and local knowledge; its exact height is an estimate |
| Research Street | Paving, tree beds, red kerbs, the auditorium drum with its arcade, D block's steps, broad ramp and stone walls, the silver jubilee sculpture, the red door and the banner slogans follow photographs and the satellite image. Sizes are judged by eye. The lamps' glow after dark is a guess |
| Jagruti | The mascot banyan stands where the positions stored in 14 photographs agree; ring, slabs, board and tree shape follow the photographs |
| Trees | Placed where the satellite image shows canopy, plus rows along the avenues. Individual positions and species are approximate |

Basements are left out. Murals and posters are original designs, not copies of the real ones; the street's banners carry the real slogans in a design of my own. People named on the plans are left out: their rooms read "Faculty cabin" or "Staff cabin". Server, power, strong and security rooms carry generic labels. Where a plan only says "office", "cabin" or "conference room", the room is named after the lab or centre whose area it is drawn in ("SPCRC Conference Room"); lobbies and stores are named by block. Rooms the plans only number keep their number.

## How it is put together

| Path | Purpose |
|---|---|
| `tools/build_floors.py`, `tools/export_floors.py` | turn floor plans into `public/data/floors.json` |
| `tools/himalaya_plan.py`, `vindhya_plan.py`, `nilgiri_plan.py` | The hand-traced plans, in the small notation read by `tools/plan_lang.py`; `tools/compare_plan.py` draws any floor beside its drawing |
| `tools/floors_data.sh` | runs every step from the extracted floors to `public/data` |
| `tools/jagruti.py`, `tools/street.py` | lay the ground around Jagruti and along Research Street; the structures are in `src/jagruti.js` and `src/street.js` |
| `tools/build_world.py` | turns map data into `world.json` and `ground.webp` |
| `tools/build_terrain.py` | turns elevation data into `terrain.bin` |
| `tools/tidy_world.py`, `tools/open_rooms.py` | last data step: clear blocked paths and doors, open sealed rooms, generic labels |
| `src/west.js`, `tools/west.py` | the dining hall's entrance, painted walls and the hostels' roof pavilions, with the paths and yard they stand on |
| `src/yards.js`, `tools/yards.py` | the canteen courts, open-air gym, Palash porch, Bakul Mess and name boards, after campus tour videos |
| `src/games.js` | the table tennis and billiards room joined to Sahana Athidi Nivas, beside David's; outline from the satellite image |
| `src/slope.js`, `src/bakul.json` | the amphitheatre, retaining walls and steps down to Bakul; the layout file is shared with `build_terrain.py` |
| `src/terrain.js` | lifts the finished scene onto the terrain |
| `src/bake.js`, `src/shadows.js` | merge fixed geometry into map tiles, cache sun shadows |
| `src/bike.js` | bicycle physics, rider and cameras |
| `src/buildings.js`, `src/landmarks.js`, `src/props.js` | buildings, special structures, street furniture |
| `src/trees.js`, `src/people.js`, `src/sky.js`, `src/ground.js` | vegetation, people and traffic, sky, terrain |
| `src/collide.js`, `src/player.js` | collision and walking |
| `src/post.js`, `src/indoor.js`, `src/textures.js` | rendering, indoor light, materials |
| `src/ui.js`, `src/audio.js` | interface and generated sound |
| `tools/walktest.js` | walks every entrance and staircase automatically |
| `tools/tour_shots.js` | renders eye-level frames of every room and path for a walkthrough on contact sheets (dev server only) |
| `tools/audit.js` | checks for blocked paths, doors and rooms, and renders review views (dev server only) |

See [CREDITS.md](CREDITS.md) for sources and licences.

## Rebuilding the data

The files in `public/data` are ready to use. Rebuilding them needs source drawings and map downloads that are not in this repository. The order of the last steps is:

1. `tools/tidy_world.py` clears doorways and paths
2. `tools/build_hostel.py` gives Palash Nivas its doorways, stairs, windows and room furniture
3. `tools/furnish.py` furnishes the other three buildings
4. `tools/navjeevan.py` widens the ring path in the OBH circle and clears room for the banyan
5. `tools/jagruti.py`, `tools/street.py`, `tools/west.py` and `tools/yards.py` lay out the ground there, `tools/door_rooms.py` works out which rooms each door joins
6. `tools/crowns.py` keeps tree crowns out of buildings and parked two-wheelers off paths

## Checks

With the dev server running, these load from the browser console: `tools/walktest.js` (entrances and stairs), `tools/hostel_test.js`, `tools/ride_test.js` (bicycle on the ramps, and every door plate against the rooms behind its door), `tools/round_test.js` (round stairs, footbridge, C4 porch, Parijaat gate) `tools/touch_test.js` (phone walking stick) and `tools/audit.js` (every searchable room, blocked paths).
