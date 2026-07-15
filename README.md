# stylelock

Room-design image generation with quality control.

Two ways in:

1. **Design an existing room photo** (pure design path): `stylelock/re_check.py` —
   checklist-based analyze → edit → re-check loop (`checklist.json`).
2. **Start from a floor plan** (floor-plan path): generate an empty room that matches
   the plan's architecture, then furnish it following the plan's layout.

## Floor-plan pipeline

```
cd stylelock
python floorplan_pipeline.py img/floor_plan_1.png
```

Stage 1 — floor plan → empty room (`empty_room_stage.py`)
- N one-shot generations (different seeds + 2 prompt phrasings, furniture in the
  negative prompt). **No edit loop** — editing an almost-right room kept breaking it.
- Each candidate gets two 0-10 scores from a vision judge (`scoring.py`):
  **structure** (walls/windows/fireplace where the plan puts them, believable
  geometry) and **emptiness** (no furniture/decor; built-ins allowed).
- Highest weighted total wins (structure 0.6 / emptiness 0.4); a close top-2 is
  settled by a direct A/B comparison. Early-stops when a candidate scores ≥9/≥9.
- Optional `cleanup_edit=True`: if the winner is structurally good but has decor,
  one low-denoise removal edit is tried and kept **only if it scores better**.

Stage 2 — empty room → furnished design (`design_stage.py`)
- The furnish instruction is written by a vision model that actually looks at the
  floor plan + the empty room, item by item, wall by wall.
- 2 furnish candidates (different seeds, denoise 0.55); both scored on
  **placement** (matches the plan, no extra furniture) and **preservation**
  (architecture unchanged vs. the empty reference), weighted 0.45/0.55.
- Then up to 2 targeted fix rounds: fix only the top issues, keep an explicit
  do-not-touch list of what's already right, lower denoise (0.4), always editing
  from the best version so far into a **new file**. A fix that scores worse is
  simply not kept — regressions can't destroy a good result.

How the design judge works (`scoring.py`) — details that turned out to matter:
- placement and preservation are **two separate vision calls** (photo+plan,
  photo+empty reference). One call holding all three images misses gross changes
  (it scored a room whose fireplace vanished as 10/10 preserved).
- placement is **computed, not rubric-guessed**: the judge labels every plan item
  correct / misplaced / missing / behind_camera and lists extra furniture; the
  score is `10 * correct/required − 1.5 per extra`. Partial progress moves the
  number, so the fix loop can tell a half-repaired room from an untouched one.
- a built-in the plan requires (fireplace) may legitimately *appear* during a
  repair whose empty reference lacked it — the preservation judge is told so.
- the judge model is `VISION_MODEL` (default gpt-4.1; gpt-4o-mini could not
  separate a broken room from a correct one).

Outputs land in `stylelock/img/runs/<run_name>/` with a `pipeline_report.json`
containing every prompt, score and decision.

Extras:
- `run_pipeline(..., style="dark industrial loft: ...")` restyles the design
  (materials/colors change, the layout is still judged against the plan);
  `experiment_styles.py` demos three styles on the same room.
- `draw_floorplans.py` draws labeled floor plans programmatically (bedroom,
  kitchen+dining, home office) for room-type variety.
- `make_report.py` compiles every run under `img/runs/` into
  `stylelock_test_report.pdf` — per-run process pages (plan → prompt →
  scored candidates → final) plus a full-width gallery of all results.
- `make_slides.py` builds `stylelock_pipeline_slides.pptx` (16:9, one
  plan → empty → design slide per room); `make_poster.py` builds
  `stylelock_poster.pptx` (36×24 in research poster). Both accept `--mock`
  to render PNG previews into `img/runs/` for visual QA.

## Setup

```
python3 -m venv .venv
.venv/bin/pip install langchain-openai langchain-core python-dotenv pillow requests
```

`stylelock/.env` needs `OPENAI_TOKEN` (vision judge + instruction writer) and
`SRP_API_BASE` / `SRP_API_KEY` (image generation, HiDream via the SRP API).

Note: the SRP `edit` endpoint is effectively single-image — passing a second
image produces noise. That's why the floor plan is never sent to the editor;
it only informs the text instructions and the judging.
