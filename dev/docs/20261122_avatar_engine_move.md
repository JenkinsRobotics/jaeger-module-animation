# Plan: Jaeger Avatar's engine moves into the animation slot

November 22, 2026. Decided by Jonathan: "yea do it but i would update the
jager animation repo to it.. since it was already configues to be a module".
It carries out the November 9 one-engine design
(`JaegerAvatar/dev/docs/vision/20261109_one_engine_design.md`).

**State of this plan (November 22, 2026, afternoon):** steps 1 to 3 are done
and run. Steps 4 and 5 are not started.
Nothing is committed in any repo. Anything marked *(Claude's call)* was not
decided by Jonathan.

Measured through the new homes (the agent's `jaeger_agent.body` opening this
module through the slot), sound muted, on a machine whose GPU was at 90 to
99% from other jobs: a scene for two 8 of 8 beats typed and 8 of 8 spoken
from a scratch copy, then 4 of 4 and 4 of 4 from Mochi's own folder; one
typed conversation of 14 turns, 14 answered with the body and mouth moving.
This module's suite: 131 passed, and 1 failed that also fails on `master`
(`test_a_broken_pack_raises_rather_than_vanishing`). Mochi's suite, with
this worktree installed in its environment: 226 passed.

## The shape

- **This repo is the engine** and fills the JaegerOS `animation` slot. It
  plays a character's body: the face controller, the player that moves the
  mouth and makes a scene's moves in time with her voice, the face page for a
  browser and the frames for a robot's panel. It knows no agent.
- **Jaeger Agent opens the slot**, the way it opens `tts` and `stt`:
  `open_part("animation", "open_body", bundle=...)`. The agent owns the
  avatar and scene tools, the persona rules, and the code that starts its
  voice loop for a body. With nothing in the slot it is a voice with no face.
- **Jaeger Avatar's app, Mochi and JP01 are bodies**: the agent plus a
  speaker, a microphone and a display. None of them holds agent settings.
- **The old contract stays** until its users have moved: the
  `/act/display/*` topics and the `play_animation`, `stop_animation` and
  `play_media` tools, used today by Mochi's older app.

## The slot's direct call

Next to `make_animation_node` (the bus node), as `open_voice` sits next to
`make_tts_node` in the voice module:

```python
from jaeger_animation import open_body
body = open_body(bundle, checksum=None, speaker=None, delay_s=0.0)
body.offers                      # {emotions, reactions, actions}: what this body can be told
body.control(op, value, ttl_ms)  # avatar-control/v1: emotion, reaction, act, gaze, speaking, jaw, stop
body.player                      # plays her clips: sound, mouth, and each scene move at its moment
body.serve()                     # the face page for a browser: its address
body.panel()                     # the face as frames for a robot's panel
body.character                   # who she is and her voice, as the bundle says
```

A bundle is the folder Jaeger Avatar exports (`avatar-runtime-bundle/v1`):
the manifest, the renderer page and its assets. *(Claude's call)* Old
bundles also carry Python files (`avatar_runtime/*.py`); the engine ignores
them and uses its own code with the bundle's data.

## What goes where

From `JaegerAvatar/jaeger_avatar/embedded/`:

| File | Goes to | Step |
| --- | --- | --- |
| `control.py` (face controller) | `jaeger_animation/avatar/control.py` | 1 |
| `server.py` (face page for a browser) | `jaeger_animation/avatar/server.py` | 1 |
| `panel.py` (frames for a robot's panel) | `jaeger_animation/avatar/panel.py` | 1 |
| `device.py`: `track`, `Speaker`, `Player` | `jaeger_animation/avatar/body.py` | 1 |
| `agent_tools.py`: `controller_transport` | `jaeger_animation/avatar/body.py` (`Body.control`) | 1 |
| `device.py`: `Device` (a body joined to the agent) | `jaeger_agent/body/device.py` | 1 |
| `agent_tools.py`: `avatar_tool`, `scene_tool`, `fitted`, `meant` | `jaeger_agent/body/tools.py` | 1 |
| `persona.py` | `jaeger_agent/body/persona.py` | 1 |
| `agent_loop.py` (starts the agent's voice loop) | `jaeger_agent/body/loop.py` | 1 |
| `agent_host.py` (a host's side of that) | `jaeger_agent/body/host.py` | 1 |
| `link.py`, `agent_tools.py`: `link_transport` (the app's `/control` link) | `jaeger_animation/avatar/link.py` | 3 |

From the rest of JaegerAvatar:

| Part | Goes to | Step |
| --- | --- | --- |
| `jaeger_avatar/packs.py` (pack format: load, validate) | `jaeger_animation/avatar/packs.py` | 4 |
| `scripts/build_embedded_mochi.py`, `build_panel_runtime.py` (bundle builders) | `jaeger_animation/avatar/build.py` | 4 |
| `app/web/kin/`, `app/web/embedded/` (the renderer) | `jaeger_animation/avatar/web/` | 4 |
| `avatar-packs/` (119 MB of characters) | stays in JaegerAvatar | not planned *(Claude's call)* |
| `jaeger_avatar/catalog.py`, `deploy.py`, `app/` | stay: they are the app | |
| `scripts/jp01_sim.py` | `jaeger_animation/avatar/` as the panel body's stand-in, or stays with JP01 | 3 |

Tests move with their code: `tests/test_device.py`, `test_agent_loop.py`,
`test_agent_tools.py`, `test_agent_bridge.py`, `test_panel.py`,
`test_embedded_bundle.py` and the controller tests.

## What stays as a bridge, and until when

- **This repo's old internals** (adapters, MScript, `characters.py`,
  `node.py`, `tools.py`, `play.py`): untouched. Mochi's older app
  (`modules/jaeger_animation.py`, `core/scenes.py`, `core/agent_face.py`,
  the editors, `interfaces/runtime.py`) uses them. They go only after each
  user has moved and old has been compared with new on the same machine.
- **`JaegerAvatar/jaeger_avatar/embedded/`**: stays in place and working
  through step 2. Until step 3 there are two copies of the moved files; a
  fix made in one is made in the other. Step 2 starts by comparing them.
- **Mochi's pinned bundle 0.3.2**: keeps the behaviour that was measured on
  November 21 until step 3.

## Steps, each with its gate

1. **New homes, nothing switched.** The files above are in this repo and in
   jaeger-module-agent, with `open_body` and the agent's `Device` opening
   the slot. *Done.*
2. **Baseline.** The split-sentence change, run where it was written. The
   real fix turned out to be in Jaeger Agent (a pause is not the end of what
   they were saying; JaegerAvatar `dev/docs/reality/STATUS.md`, November 22).
   *Done: all suites pass; 12 of 12 long sentences answered once and whole.*
3. **Switch the bodies.** *Done, November 22.* Mochi (`mochi_live.py`), the
   JP01 stand-in (`JaegerAvatar/scripts/jp01_sim.py`) and the Jaeger Avatar
   app all run Jaeger Agent's own worker (`jaeger_agent.body`). Mochi and the
   JP01 stand-in get their body from this module through the slot; this
   worktree is installed in `Mochi/venv` and `JaegerAvatar/.agent-venv`
   (`pip install -e`, no dependencies touched), and pinned in JaegerAvatar's
   `requirements-agent.txt`. The agent's files are gone from
   `jaeger_avatar/embedded/`, which keeps `control.py`, `server.py`,
   `panel.py` and `link.py`. *Still two copies:* those four files, here and
   there, until step 4. The app's page is its own body: its server runs on
   Python 3.13 without Jaeger packages, so it uses JaegerAvatar's copy of
   the controller and link, not this module.
4. *Started November 30, 2026:* `jaeger_avatar/packs.py` is here as
   `jaeger_animation/avatar/packs.py`, with `looks()` and `open_look()` so a
   pack folder plays without an export (the 48 clip-style looks, tested). The
   renderer, its driver and the universal stream follow
   `Mochi/dev/docs/20261130_hardware_template_design.md`, which replaces the
   byte-for-byte bundle gate below with a rendered-frame comparison.
   **Renderer and bundle builders move here.** Bundles become data only.
   Gate: a bundle built here is byte for byte the one built there.
5. **Old internals.** Per the November 9 design: each format's Python
   renders are captured, the engine's own output is reviewed beside them,
   then the old adapter goes. Not scheduled.

## Where each part runs

| Python | Has today | Needs for step 3 |
| --- | --- | --- |
| `Mochi/venv` (3.11) | agent, voice, hearing, JaegerOS, this module from `.worktrees/dev` (since November 22) | done |
| `JaegerAvatar/.agent-venv` (3.11) | agent, voice, hearing, JaegerOS | this module from `.worktrees/dev` |
| `JaegerAvatar/.venv` (3.13, the app's server) | no Jaeger packages | nothing: this module needs Python below 3.13, so the app's server keeps its own small host class and starts `python -m jaeger_agent.body.loop` in `.agent-venv` *(Claude's call)* |

## Open, for Jonathan

- **One process or two.** Today the agent's voice loop runs as its own
  process and the body lives in the host's process; they talk over a pipe.
  Step 1 keeps that, because it is what was measured. The voice and hearing
  modules are opened inside the agent's process. Doing the same for the body
  (the body as one of the engine's outputs, beside the speaker) would remove
  the pipe for Mochi and JP01 and most of `Device`. It changes how a scene's
  lines are paced, so it needs its own old-against-new run. *(Claude
  proposes it as a step after 3.)*
- **Where the characters live.** `avatar-packs/` stays in JaegerAvatar in
  this plan. The engine here plays bundles and never reads that folder.

## What is left to run

1. Everything above again on a quiet machine. On November 22 the GPU was
   held by other jobs and macOS stopped GPU work mid-run several times
   ("Command buffer execution failed: Impacting Interactivity"; in the model
   it shows as `llama_decode returned -3`), which ended 4 of about 20 runs
   early. Timings from that morning are not to be trusted.
2. The JP01 stand-in and the Jaeger Avatar app through the new homes, old
   and new alternated, once they are switched.
3. Sound by ear, a real microphone and speaker, and JP01's hardware.
