# Ship models for the shield overview (greybox)

Top view of the player's ship inside the shield ring, instead of one generic ship shape (idea I-023).
Greybox quality on purpose: each model is a coarse blockout that shows the ship's layout, not a copy of the game's ship.

## Rules

- Every model is our own geometry, built from boxes, extruded outlines and cylinders in `ships.py`.
- Length, span and the hull width at a few stations were measured on a top-view reference chart
  (project file `Ship Designs/`); the outlines and blocks themselves are our own simplification.
  Nothing is traced or extracted; no game meshes, textures, markings or logos are used
  (Star Citizen Developer Terms: no game artwork).
- Look C, flat outline (Martin, 2026-12-21): flat shape in the theme's raised colour, the model's edges as thin lines,
  a thicker outline around it. `ships.py` renders two white masks per ship (`-fill`, `-lines`); the outline is
  cut from the fill mask (fill minus an eroded copy), so the colours can follow the theme.
- One model per ship, keyed by the ship name the telemetry sends (for example `RSI_Constellation_Mk5_Centaurus`).
  Ships without a model keep the generic shape.

## Status

| Ship | Telemetry name | Length | Name |
|---|---|---|---|
| RSI Polaris | `RSI_Polaris` | 155 m | to check in game |
| RSI Galaxy | `RSI_Galaxy` | 120 m | confirmed (recordings 2026-12-22) |
| RSI Perseus | `RSI_Perseus` | 100 m | to check in game |
| RSI Constellation Mk V Centaurus | `RSI_Constellation_Mk5_Centaurus` | 82.5 m | confirmed (recording 2026-12-20) |
| RSI Hermes | `RSI_Hermes` | 65 m | to check in game |
| RSI Apollo Medivac | `RSI_Apollo_Medivac` | 64.5 m | to check in game |
| RSI Constellation Andromeda | `RSI_Constellation_Andromeda` | 61 m | to check in game |
| RSI Zeus Mk II CL | `RSI_Zeus_CL` | 46 m | to check in game |
| RSI Meteor | `RSI_Meteor` | 30 m | to check in game |
| RSI Mantis | `RSI_Mantis` | 30 m | to check in game |
| RSI Scorpius | `RSI_Scorpius` | 24 m | to check in game |
| RSI Aurora Mk II | `RSI_Aurora_Mk2` | 23.6 m (wings unfolded) | confirmed (recordings 2026-12-29) |
| RSI Aurora Mk I CL | `RSI_Aurora_CL` | 18 m | to check in game |
| RSI Salvation | `RSI_Salvation` | 14.5 m | to check in game |
| RSI Ursa Rover (ground vehicle) | `RSI_Ursa_Rover` | 7.6 m | to check in game |
| RSI Skylark | `RSI_Skylark` | 7 m | to check in game |

Martin approved the first, simple shapes on 2026-12-21. All 15 were rebuilt since then in the standard of the later ships, with
widths measured along the hull on the RSI chart: the Polaris on 2026-12-25 (120 parts instead of 20, approved the same day), the
others on 2026-12-27 because Martin found that they no longer matched the standard, the big ones above all. He approved the example, the Galaxy
(136 parts instead of 18), the same day, and merged all 14 on 2026-12-28 (PR 34). The silhouettes now cover the chart's by 94 to 98 %
(big ships and fighters, before: 69 to 87 %) and by about 90 % (Salvation, Ursa Rover, Skylark). The Skylark, the Ursa Rover and the Salvation are only
27, 31 and 59 pixels long on the chart, so their inner parts are our own simplification. Apollo and Hermes share one hull.

The Aurora Mk II is not on the RSI chart. It was added on 2026-12-29 (97 parts), measured on a true-to-scale plan from Martin
(23.6 x 27.6 m in flight; reference only) with a top view in the Star Citizen Wiki for the inner plates. The wiki picture has
perspective, so its proportions are not used. The ship is drawn as it flies, with the wings unfolded, and without a module in the tail
frame. The silhouette covers the plan's by 94 %. The swept wings end far behind the hull, so the ship is moved forward by 1.8 m to fill
the ring better.

The big ships are drawn very small for their size: on the 1920 x 720 touchscreen a ship is only about 140 pixels long, for the Polaris less than one
pixel per metre. Neighbouring parts therefore share their edges: two lines less than two pixels apart would run together.

Anvil ships (reference: Martin's Anvil chart, 2026-12-23). Martin approved the example, the F7C Hornet Mk II, and
all other shapes on 2026-12-24 (F8C Lightning after one rework).
Confirmed in game (Martin, 2026-12-24): `ANVL_Hornet_F7CM_Mk2`, which gets the Super Hornet model. The other class
names are still to check:

| Ship | Telemetry name | Length |
|---|---|---|
| Anvil F7C Hornet Mk II | `ANVL_Hornet_F7C_Mk2` | 22.5 m |
| Anvil F7A Hornet Mk II (same model as the F7C) | `ANVL_Hornet_F7A_Mk2` | 22.5 m |
| Anvil F7C-M Super Hornet | `ANVL_Hornet_F7CM` (game: `ANVL_Hornet_F7CM_Mk2`) | 25.5 m |
| Anvil C8 Pisces | `ANVL_Pisces` | 12 m |
| Anvil Arrow | `ANVL_Arrow` | 16 m |
| Anvil Hawk | `ANVL_Hawk` | 17 m |
| Anvil Terrapin | `ANVL_Terrapin` | 20 m |
| Anvil Hurricane | `ANVL_Hurricane` | 22 m |
| Anvil Gladiator | `ANVL_Gladiator` | 22.5 m |
| Anvil F8C Lightning | `ANVL_Lightning_F8C` | 26 m |
| Anvil Legionnaire | `ANVL_Legionnaire` | 32 m |
| Anvil Valkyrie | `ANVL_Valkyrie` | 46 m |
| Anvil Asgard | `ANVL_Asgard` | 48 m |
| Anvil Paladin | `ANVL_Paladin` | 53 m |
| Anvil Crucible | `ANVL_Crucible` | 90 m |
| Anvil Liberator | `ANVL_Liberator` | 123.4 m |
| Anvil Carrack | `ANVL_Carrack` | 126.5 m |

For the Anvil ships the widths were measured at regular stations along the hull and the finished silhouettes were
compared with the chart by overlay; the outlines were then reduced to a few points per part.

Drake ships (reference: Martin's Drake chart, 2026-12-24). Martin's standard for them is the reworked F8C Lightning; he
approved the example, the Cutlass Black, and all other shapes on 2026-12-25. The ships on the chart have no names; they were named by comparing
their size with the official ship matrix. Cutter, Dragonfly, Mule and Kraken came from his second chart (2026-12-25, with names and
lengths; shapes approved the same day). The Mule and the Dragonfly are only 50 and 72 pixels long there, so their inner parts are our own simplification.
Confirmed in game (Martin, 2026-12-25): the Marauder sends the maker "Drake Interplanetary" and a class name with
"DRAK" and "Marauder". The other class names are still to check:

| Ship | Telemetry name | Length |
|---|---|---|
| Drake Cutlass Black (same model for Red, Blue, Steel) | `DRAK_Cutlass` | 37.5 m |
| Drake Mule | `DRAK_Mule` | 4.2 m |
| Drake Dragonfly (same model for all variants) | `DRAK_Dragonfly` | 6 m |
| Drake Pitbull | `DRAK_Pitbull` | 6 m |
| Drake Buccaneer | `DRAK_Buccaneer` | 15.25 m |
| Drake Golem (same model for the Golem OX) | `DRAK_Golem` | 15.5 m |
| Drake Marauder | `DRAK_Marauder` | 20 m |
| Drake Cutter (same model for Scout, Rambler) | `DRAK_Cutter` | 20 m |
| Drake Herald | `DRAK_Herald` | 24.75 m |
| Drake Clipper | `DRAK_Clipper` | 26.5 m |
| Drake Vulture | `DRAK_Vulture` | 34 m |
| Drake Corsair | `DRAK_Corsair` | 53 m |
| Drake Caterpillar | `DRAK_Caterpillar` | 111.5 m |
| Drake Ironclad (same model for the Assault) | `DRAK_Ironclad` | 117 m |
| Drake Kraken (same model for the Privateer; not in the game yet) | `DRAK_Kraken` | 270 m |

Clipper, Corsair, Caterpillar, Ironclad and Kraken are lopsided, so their hull is not on x = 0: the middle of the whole ship is,
which keeps it centred in the shield ring.

Grey's Market ships (reference: Martin's chart, 2026-12-26, with names and lengths). Martin approved both the same day, the Shiv as
the example. The Basher is lopsided, so it is not in the SYMMETRIC list of `export.py`.
The class names come from the wiki database (api.star-citizen.wiki). Martin's test of pull request 31 brought no complaint ("alles perfekt"), but
the text the game sends is not noted yet:

| Ship | Telemetry name | Length |
|---|---|---|
| Grey's Market Shiv | `GLSN_Shiv` | 37.5 m (36 m on the chart) |
| Grey's Market Basher | `GLSN_Basher` | 13.7 m |

Origin ships (reference: Martin's Origin chart, 2026-12-26, with names and lengths). He approved the example, the M80, and all
other shapes the same day. The finished silhouettes cover 93 to 99 % of the chart's. The X1 is only 63 pixels long there, so its inner parts are our own
simplification (87 %). The class name of the M80 is known from
his cockpit screenshots (zone name `ORIG_m80`). The names of the X1, 85X, 100i, 315p, 400i, 600i and 890 Jump come from the wiki database
(api.star-citizen.wiki); those of the M50, M60 and 300i follow the same pattern. To check in the game:

| Ship | Telemetry name | Length |
|---|---|---|
| Origin X1 (same model for all variants) | `ORIG_X1` | 5.5 m |
| Origin M50 | `ORIG_M50` | 11 m |
| Origin M60 | `ORIG_M60` | 11.74 m |
| Origin 85X | `ORIG_85X` | 13 m |
| Origin 100i (same model for the 125a and 135c, see `SAME_HULL` in `shipModels.ts`) | `ORIG_100i` | 19 m |
| Origin 300i (same model for the 315p, 325a and 350r) | `ORIG_300i` | 27 m |
| Origin M80 | `ORIG_M80` | 32 m |
| Origin 400i | `ORIG_400i` | 60 m |
| Origin 600i Explorer (same model for the Touring) | `ORIG_600i` | 92 m |
| Origin 890 Jump | `ORIG_890Jump` | 205 m |

Aegis, ARGO, Crusader and MISC ships (reference: Martin's four charts, 2026-12-28, with names and lengths). He approved the example, the
Hammerhead, the same day, and merged all of them that evening after the joint test build ("Top", pull request 36). The finished silhouettes cover 94 to 99 % of the chart's. The
RAFT (90 %) has many thin pipes that are drawn as blocks. The ATLS (84 %) is only about 60 pixels long on the chart, and the Raptor and the
Pelican about 100, so their inner parts are our own simplification. The Mule on the ARGO chart is Drake's, which has its model already.

"Wiki" means that the class name was looked up in the wiki database (api.star-citizen.wiki); the others follow the same pattern. All of
them are still to check in the game:

| Ship | Telemetry name | Length | Name |
|---|---|---|---|
| Aegis Gladius (same model for the Valiant) | `AEGS_Gladius` | 20 m | pattern |
| Aegis Avenger (same model for Titan, Stalker, Warlock) | `AEGS_Avenger` | 20 m | wiki |
| Aegis Eclipse | `AEGS_Eclipse` | 20 m | pattern |
| Aegis Sabre (same model for all variants) | `AEGS_Sabre` | 24 m | pattern |
| Aegis Vanguard (same model for Warden, Sentinel, Harbinger, Hoplite) | `AEGS_Vanguard` | 38.5 m | pattern |
| Aegis Redeemer | `AEGS_Redeemer` | 51 m | pattern |
| Aegis Retaliator | `AEGS_Retaliator` | 70 m | pattern |
| Aegis Hammerhead | `AEGS_Hammerhead` | 115 m (120 m in the ship matrix) | pattern |
| Aegis Tiburon | `AEGS_Tiburon` | 121 m | wiki |
| Aegis Reclaimer | `AEGS_Reclaimer` | 155 m | pattern |
| Aegis Idris-P (same model for the Idris-M) | `AEGS_Idris` | 242 m | pattern |
| ARGO ATLS (same model for the GEO) | `ARGO_ATLS` | 2 m | pattern |
| ARGO MPUV Personnel (same model for all variants) | `ARGO_MPUV` | 9.3 m | wiki |
| ARGO SRV | `ARGO_SRV` | 31.4 m | pattern |
| ARGO RAFT | `ARGO_RAFT` | 39.5 m | pattern |
| ARGO MOLE | `ARGO_MOLE` | 45 m | wiki |
| ARGO MOTH | `ARGO_MOTH` | 45 m | wiki |
| Crusader Intrepid | `CRUS_Intrepid` | 23 m | wiki |
| Crusader Ares Ion | `CRUS_Starfighter_Ion` | 27 m | wiki |
| Crusader Ares Inferno | `CRUS_Starfighter_Inferno` | 27 m | pattern |
| Crusader Spirit C1 (same model for the E1) | `CRUS_Spirit` | 47.5 m | pattern |
| Crusader Spirit A1 | `CRUS_Spirit_A1` | 47.5 m | wiki |
| Crusader Mercury Star Runner | `CRUS_Star_Runner` | 56 m | wiki |
| Crusader Hercules C2, M2 and A2 (they look the same from above) | `CRUS_Starlifter` | 94 m | wiki |
| MISC Raptor | `MISC_Raptor` | 4.3 m | wiki |
| MISC Pelican | `MISC_Raptor_Cargo` | 4.3 m | wiki |
| MISC Reliant Kore (same model for all variants) | `MISC_Reliant` | 14.5 m | wiki |
| MISC Hull A | `MISC_Hull_A` | 17 m | pattern |
| MISC Prospector | `MISC_Prospector` | 24 m | pattern |
| MISC Fortune | `MISC_Fortune` | 26 m (drawn 24 m long on the chart) | wiki |
| MISC Starlite | `MISC_Starlite` | 32 m | wiki |
| MISC Freelancer (same model for all variants) | `MISC_Freelancer` | 38 m | pattern |
| MISC Hull B | `MISC_Hull_B` | 46 m | wiki |
| MISC Starlancer MAX | `MISC_Starlancer_MAX` | 83 m | pattern |
| MISC Starlancer TAC | `MISC_Starlancer_TAC` | 83 m | pattern |
| MISC Hull C | `MISC_Hull_C` | 91 m | pattern |
| MISC Starfarer (same model for the Gemini) | `MISC_Starfarer` | 101 m | pattern |

The Hull A, B and C are drawn folded, as on the chart, without cargo. The Mercury Star Runner, the Intrepid and both Ares are lopsided, so they are not in the
SYMMETRIC list of `export.py`. MOLE and MOTH share one hull, as do both Starlancers, both Spirits, both Ares, and the Prospector and the Fortune.

The app matches a model by the class name; a model also covers class names that contain all words of its id
(`RSI_Aurora_CL` covers `RSI_Aurora_Mk1_CL`). At the same number of words the id whose words come first wins
(`ANVL_Valkyrie_Liberator` is a Valkyrie). SETUP › CONNECTION › SHIP DATA shows the class name of the current ship.

## Build

1. Get Blender's Python module (Python 3.11): `pip install bpy` (Blender 5.0.1 was used).
2. `python ships.py <out_dir> [ship_id ...]` renders per ship `<id>-top.png` (shaded orthographic top view, nose up,
   transparent background, 1024 x 1024), `<id>-persp.png` (three-quarter view for reviewing the model) and the
   look C masks `<id>-fill.png` and `<id>-lines.png` (512 x 512, same framing as the top view).
   Cycles on the CPU, 48 samples, about 25 s per ship. `SHIP_SAMPLES=16` gives a quick preview,
   `SHIP_SHADED_TOP=0` skips the shaded top view, `SHIP_SAVE_BLEND=1` also saves `<id>.blend`.
3. `python export.py <out_dir>` (needs Pillow) writes the three masks per ship that the app uses to
   `ui/src/lib/ships/` (`<id>.fill.png`, `<id>.lines.png`, `<id>.outline.png`, 320 x 320, greyscale).
   For every symmetric ship (whole makers by prefix, the others in the SYMMETRIC list) it drops edge lines that appear on one side only.
   `ui/src/lib/ShieldDiagram.svelte` colours them with the theme: fill `--raised`, lines `--line`, outline `--dim`.
