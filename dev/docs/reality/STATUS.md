# Release 0.8.0 — December 2, 2026

Release CI follow-up: use the supported macOS 15 runner; GitHub cancelled
the macOS 14 jobs before execution because that runner configuration is no longer
supported. Runtime/package contents and the published version tag are unchanged.

Publishes the avatar/rendering adapters accumulated on `dev`, including the
Pill-Bot adapter, timed mouth poses and renderer startup fixes described below.
Package, release marker and module-discovery versions now agree at 0.8.0.

The placeholder CI was replaced with Python correctness checks, the actual
non-GPU test suite and wheel-resource checks. Validation: 198 passed, 11 GPU/slow
checks deselected. A clean wheel includes the Three runtime and avatar renderer
assets without bytecode. This release does not add new physical-panel or GPU
qualification beyond the earlier checks recorded below.

# Nexus Pill-Bot adapter — December 1, 2026

Version 0.7.0 renders the separate `pill_bot` avatar pack. JaegerAI's published
Nexus capsule painter (822a3437d4bb, Apache-2.0) is adapted into focused face,
shell/stage, HUD, waveform and state modules. It uses the existing spring rig,
five-vowel mouth controls, gaze, emotion and frame stream; no second assistant,
voice engine or JaegerAI installation is required. Geometry, palette, appearance
variants, action definitions, card and source snapshots belong to the pack.

Obsidian, Pearl and Ceramic reproduce the source's shaded Canvas capsule
(simulated depth, not a rotatable 3D mesh). Screen draws just the same animated
face. Clock, smooth/matrix rendering, framing and waveform controls are exposed
as pack actions; Stop clears temporary styles and HUD. The inherited painter
can consume affect channels, but the host uses its common rig rather than
importing the JaegerAI AffectEngine. No host-memory telemetry is fabricated.

Verified: all four looks produced live frames at 96×64, accepted speech/emotion
controls and stopped cleanly; 768×768 renders and clock were visually inspected.
The six imported expression, depth, pixel-grid and clock tests pass. The 198
non-GPU tests pass after updating provenance records for the new adapter. This
is not a fresh full-catalog GPU or physical-screen qualification.

# Renderer startup bursts — December 1, 2026

The pack host now accepts 128 pending connections instead of TCPServer's default
five. Chromium's ES-module request burst could reset an asset connection on
macOS, leaving the entire renderer blank. Reproduced through Agent's real server:
the same probe rendered pixels after increasing the queue. All seven Agent UI
flows now pass, including 2D/3D/64-pixel avatar switching; 17 non-GPU pack-body
tests pass. This changes no renderer, pack asset, stream format or permissions.

# Head performance assets — December 1, 2026

Version 0.6.0 adds optional pack-local `render.performance_asset` to jaeger-head.
All three head views expose those vector clips as named actions; they support
replacement, replay, seeking for authoring previews, and Stop. Speech interrupts
a performance so the live phoneme rig remains responsive. The engine contains
no Mochi or Jaeger performance geometry: assets and square layout are pack data.
Pack-defined expression contours/presets and solid, emotion or cycling colours
share the live face painter across all head views. Colour and eye expressions
continue during speech; recorded performances yield to phonemes. Stop clears
all temporary styles. Optional `ink_colors` lets neutral performance ink follow
the live palette without tinting coloured details. The same asset validation
is used by Avatar and Animation.

Verified: expression/phoneme interpolation and all three head renderers with
performance playback, Stop, live speech priority, colour cycling, expression
expiry and reset. The previously timed-out screen-body test passes in isolation;
full-catalog GPU smoke qualification below remains separate.

# Vector performance assets — December 1, 2026

The allowlisted `vector-clip` / `screen` renderer reads pack-local vector-clip/v1
JSON: bounded Canvas paths, gradients, transforms and indexed pose timelines.
It renders at the host's requested size and uses the existing frame stream.
Named actions can be replayed/replaced; Stop resets them. No pack JavaScript or
external video/image is executed. Mochi Classic Vector is its first consumer,
with ten recreated video performances and original 24 fps pose timing. These
recorded performances do not claim live phoneme animation.

Validation: 198 tests passed with the all-catalog GPU smoke test deselected;
the new Mochi vector stream/action/Stop integration test also passed. The
full-catalog run encountered intermittent startup timeouts on other live looks;
full-catalog GPU qualification remains incomplete. The hidden browser now pumps
Playwright events while idle so page errors are delivered promptly.

# Speech poses and pack-owned Jaeger rig — December 1, 2026

Version 0.5.0 adds an atomic, expiring `mouth` control to avatar-control/v1:
normalized jaw/wide/round/teeth/shut/tuck, five vowel weights (aa/ee/ih/oh/ou),
and a discrete viseme name. Existing scalar mouth controls remain supported.
Player follows the speaker start, or an explicit monotonic `started_at_s`
from a presentation-only host. Quiet audio is gated; short/final frames are
retained; timed phonemes override modest acoustic fallback shapes. Closure
controls bypass pose smoothing, and Stop clears all mouth state.

Sprite and clip packs select their declared vowel/closure or open/closed
states. Procedural adapters receive `mouth_param` and `amplitude_param`
without restarting their script. These controls contain no character assets.
The Jaeger head adapter reads paths, palette, eye geometry and mouth poses
from the selected pack's `render.asset` (`vector-face-rig/v1` JSON). Its 2D,
3D and screen views share continuous curves and a face texture sized to the
display, up to 2048 pixels. Jaeger's pack defines oval, happy, sad, angry, sleepy, surprised, heart/love
and evil eye contours and corresponding mouth contours. One four-cubic topology
morphs continuously, including blinks and speech. The shared evil emotion pose
is available to the host; the character-specific artwork stays in its pack.
Existing unrelated built-in rigs keep their artwork.

# Jaeger mascot renderer — December 1, 2026

The pack loader and renderer accept `jaeger-head` with `2d`, `3d`, and `led`
presets. The vector and geometric 3D shells share one animated face with the
face-only screen output. `defaults.accent` or the renderer page's `accent`
query parameter accepts a six-digit hex color for the crest and side panels;
invalid values use blue. Existing avatar-control/v1 emotion, gaze, jaw and Stop
commands drive all views. A `preview=1` renderer-page option fits the
live canvas into its host window without changing stream dimensions; Agent
uses this direct preview to avoid a second RGB decoding loop in WebKit. Three.js runtime build files are now tracked so a
fresh checkout/wheel can load its renderer. The existing discovery warning
behavior is also reflected in its stale test and docstring. This adds no agent or physical hardware control.

# STATUS — JaegerAnimation

**0.1.0 · 2026-07-26 · all six adapters render; ships a character.**

Ported from Mochi into a standalone JaegerOS module. JaegerAI was not
modified. Framework gaps hit along the way were built on JaegerOS branch
`jaeger-animation` (FN-1..FN-5, all resolved).

## Works — verified, not asserted

- **All seven adapter types render** — `image` (incl. `.bmp`), `gif`, `sprite`,
  `bitmap` (1-bit JSON), `math` (procedural scenes), `video` (with the
  `[video]` extra), plus `mscript` sequences. Verified at 8x8, 64x64 and 24x1: one asset, any
  display geometry, which is the property the whole design rests on.
- **The node** — `/act/display/play` and `/act/display/play` in; `DisplayFrame`
  (with pacing), `DisplayState`, `DisplayStats`, `DisplayFrame`,
  `DisplayState` out. No renderer inside, no frame callback.
- **Three declared surfaces** — topics, tools (`play_animation`,
  `stop_animation`, `play_media`), and a `config:` slice, matching what
  `kokoro_tts` and `whisper_stt` ship.
- **The JaegerOS-only pin** — a venv holding only `jaeger-os` +
  `jaeger-animation` renders frames, binds the slot, and passes the
  suite. `jaeger_ai`, `mochi`, `animacore` absent, enforced by an
  import-parsing test.
- **Discovery** — `discover_modules()` binds `slot: animation` through
  the `jaeger_os.module_roots` entry point.
- **The player** — `python -m jaeger_animation.play`, headless or a
  PySide6 window.
- **Character packs** — a self-contained folder with a `character.yaml`
  declaring what it is and how to run it, the same shape as a module one
  tier down. This is the format Anima Studio exports and this engine
  consumes; the loader is strict and names the offending file. Persona
  lives in the pack: the engine hardcodes no expression names, it reads
  the character's own vocabulary.
- **The `emotes` demo character** — nine emotions x two mouth states on a
  9x2 atlas. Column selects emotion, row selects open (talking) or closed
  (idle), so alternating rows on one column is a mouth flap. All 18
  states render at 64x64, 128x128 and 480x320.
- **The preview walk** — `play --character emotes --cycle` steps through
  every named expression in a window; `--headless` runs the same code
  path, so the demo is tested rather than merely available.
- **Sprite grid addressing** — `params={"cell": n, "grid": (cols, rows)}`,
  so a caller picks frame 12 of an evenly-cut sheet without pixel
  arithmetic. `src` rects still work for irregular atlases.
- **105 tests pass.**

## Fixed since the first audit

Three of six adapters were broken, each for a different reason, and all
three looked fine because the suite only asserted adapters could be
*constructed*:

- **`bitmap`** — extension routing sent `.bmp` to it, but it renders
  1-bit packed monochrome from JSON. It was `json.loads()`-ing binary.
  `.bmp` is an image; `.json` is a bitmap.
- **`math`** — every real scene subclasses `Animation` and imports
  `plugin_core.*` (Mochi) or `mscript.*` (JaegerAI); the adapter looked
  for a `MathScript` base no content had heard of. It now accepts both
  lineages and resolves those import names during scene load, scoped so
  they never leak into `sys.modules`.
- **`video`** — a missing optional codec raised a bare
  `ModuleNotFoundError`. It now names the extra.

Also: a scene that raises now raises. Returning `None` was
indistinguishable from "clip ended", which is how a scene that never
rendered looked like one that finished.

**There is now a render test per adapter, plus a guard that fails if a
new adapter arrives without one.** Constructing an adapter proves
nothing; that is what let three broken ones ship.

## Motion scripts

`.mscript` sequences other assets (`MATH K[1] D[11.0] FG[...]`) rather
than producing pixels itself. `MScriptAdapter` plays one by binding each
command to a real adapter and pumping frames from whichever is active —
composition, not a second engine (a test asserts it contains no decoder).

The reasoning: a character supplies motion scripts, or a caller sends a
list of commands, and the node executes the sequence. The script is
character content and playing content is this module's job. (Contrast
`/act/timeline/run`, which coordinates animation WITH tts and motor — that
is cross-module orchestration and still belongs to the consumer.)

Verified against Mochi's real scripts: 6/6 play. One (`eyes.py`, via
`demo_math_eyes_sequence`) needs >=64px width — a scene assuming a
minimum size, not an engine fault; the engine raises naming the failure
rather than rendering nothing.

## Not built

- **README and `docs/index.html` still carry template placeholders**
  (18 and 46 respectively).
- **Nothing pushed.** All work is local.

## Ready for Mochi?

**For a first cut, yes — with a stated limit.** Mochi's animation-only
milestone needs a face rendered in a window from gif/png assets, and
that path is verified working. It does not need procedural, video, or
the tools.

**As "the universal animation engine", no.** Half of it does not run.

## The avatar engine arrives — November 22, 2026

Jaeger Avatar's engine is moving into this module, to fill the `animation`
slot as the one engine ([the plan](../20261122_avatar_engine_move.md)).
`jaeger_animation/avatar/` holds the face controller, the face page server,
the panel output and the player that moves the mouth with her voice, and
`open_body(bundle)` is the slot's direct call beside `make_animation_node`.

Run on November 22: this suite, 131 passed and 1 failed
(`test_a_broken_pack_raises_rather_than_vanishing`, which fails on `master`
too and was not touched). Jaeger Agent opened Mochi's bundle 0.3.3 through
the slot and ran a scene for two (12 of 12 beats typed, 12 of 12 spoken
across the scratch and real folders) and a typed conversation (14 of 14
turns), sound muted. Mochi's `mochi_live.py` now runs this way, with this
worktree installed in Mochi's environment; Mochi's own suite passes (226).

Everything this module did before is untouched. The renderer and the bundle
builders are still in JaegerAvatar, and the JP01 stand-in and the Jaeger
Avatar app still use JaegerAvatar's own copy of these files.


## Shared robot screen support — December 1, 2026

Development version 0.4.0 adds public animation-slot helpers for pack discovery,
asset bodies and motion-script validation. JaegerAgent now owns Mochi's launcher
and project UI; the animation engine continues to own all body rendering and
stream production.

The common audio Player supplies normalized `wide`, `round` and `teeth` mouth
weights beside `jaw`, with silence, interruption and timed lip-mark handling.
The live host accepts these optional avatar-state/v1 fields; older producers
remain compatible. Pack bodies now expose presentation dynamics using Avatar's
existing trait/energy rules. No physical LED/NeoPixel channel protocol changed.

Validation: 190 regular tests passed. The separate slow catalog test also
passed, rendering all 112 looks in 102 seconds. No physical panel was driven.
