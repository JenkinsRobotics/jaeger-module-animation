# docs/ — the Jaeger Animation site

`index.html` is this repository's public page. It says what Jaeger Animation
is, what works in the current release, what is not done, how to install it
and what has shipped. It is published at
<https://jenkinsrobotics.github.io/jaeger-module-animation/>.

## Where it lives

- **Source:** `docs/index.html` on `master`. Edit it on `dev`; it reaches
  `master` with a release.
- **Published copy:** the root of the `gh-pages` branch holds a copy of
  `docs/index.html`, and GitHub Pages serves that branch. A change to the
  page is not public until the copy on `gh-pages` is updated.

The page is one file. All CSS and JavaScript are inline; the only external
asset is the Jenkins Robotics logo.

## The standard it follows

The page is the Jaeger ecosystem's standard site template (from
`Jaeger-Template`), filled in for this repository. Keep the template's CSS,
sections and scripts as they are, so every Jaeger repository's page looks
like part of one family. Only the content changes: the text, the feature
cards, the architecture boxes, the install steps and the milestones.

One CSS change from the template is deliberate: `.install-grid` uses
`grid-template-columns: minmax(0, 1fr)` and `.step` has `min-width: 0`, so a
long command scrolls inside its box and does not widen the page on a phone.

## Where the claims come from

Nothing on the page is invented. Each statement comes from this repository:

| On the page | Source |
| --- | --- |
| Version, licence, Python range, extras | `VERSION`, `jaeger_animation/__init__.py`, `jaeger_animation/module.yaml`, `pyproject.toml`, `LICENSE`, the `v0.8.0` tag |
| Install and run commands | `README.md`, exactly as written there |
| Slot, topics and tools | `jaeger_animation/module.yaml` |
| What works, what was checked, what is not done | `dev/docs/reality/STATUS.md` |
| The move from Jaeger Avatar and its open steps | `dev/docs/20261122_avatar_engine_move.md` |
| Pack formats, renderers, the video and audio streams | `jaeger_animation/avatar/` |

Rules for editing:

- A solid card is something in the current release. Anything STATUS or the
  plan records as not done, not qualified or not scheduled goes in the
  dashed `feature dev` group under "not in this release".
- Milestones use `milestone done` for what shipped, `milestone next` for
  the next open work, and a plain `milestone` for later work.
- Write plain, specific sentences. No superlatives.
- The status badge reads `Release <version> · <date of the tag> · Apache-2.0`.
- Link only to pages that exist. `github.com/JenkinsRobotics/JP01` and
  `/Jaeger-AI` return 404 and are not linked.

## When a release changes the page

1. Update the badge, the "What works in ..." headline, the release
   paragraph and the roadmap from `STATUS.md` and the new tag.
2. Move a dashed card to the solid group only when STATUS records it as done.
3. Check it:
   - `grep -c '{{' docs/index.html` prints `0`.
   - There is exactly one `<h1>` and every `<img>` has `alt`.
   - `git diff --check` is clean.
   - At 1280 and 390 pixels wide the page does not scroll sideways.
   - Every external link returns 200.
4. After the release is on `master`, copy `docs/index.html` to the root of
   `gh-pages`.
