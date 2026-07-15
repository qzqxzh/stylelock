"""scoring.py — two-score judges for the floor-plan pipeline.

Instead of a pass/fail checklist, every image gets two 0-10 scores:

  empty room stage : structure (matches the floor plan) + emptiness (no furniture/decor)
  design stage     : placement (furniture matches the floor plan) + preservation
                     (architecture unchanged vs. the empty-room reference)

Each judge is one vision call that must answer in JSON. Scores are combined into
a weighted total that the pipeline uses to pick the best candidate.
"""
from helpers import look_at_image, look_at_images, extract_json

# Structure is weighted higher than emptiness: a structural mistake can't be
# fixed by editing, while leftover decor can.
EMPTY_WEIGHTS = {"structure": 0.6, "emptiness": 0.4}
# Preservation slightly above placement: a broken room is worse than a
# misplaced sofa, and it's the failure mode edits keep introducing.
DESIGN_WEIGHTS = {"placement": 0.45, "preservation": 0.55}

# Shared convention so the prompt writer and the judges map plan walls to the
# photo the same way.
CAMERA_CONVENTION = """Camera convention (use it to map floor-plan walls onto the photo):
the photo is taken from where the floor plan shows the DOOR, looking into the room.
To map plan walls to the photo: first find the DOOR on the plan, then mentally
rotate the plan so the door's wall is at the BOTTOM. Now: top wall = the photo's
far/back wall; left wall = the photo's left wall; right wall = the photo's right
wall; the bottom wall (the door's own wall) is BEHIND the camera — anything on it
is not visible in the photo."""


def _clamp(x, lo=0.0, hi=10.0):
    try:
        return max(lo, min(hi, float(x)))
    except (TypeError, ValueError):
        return 0.0


def _ask_json(image_paths, prompt, max_tokens=3000):
    """Vision call that must return JSON; one retry if parsing fails."""
    text = look_at_images(image_paths, prompt, max_tokens=max_tokens)
    try:
        return extract_json(text)
    except (ValueError, KeyError):
        text = look_at_images(
            image_paths,
            prompt + "\n\nIMPORTANT: reply with ONLY the JSON object, nothing else.",
            max_tokens=max_tokens,
        )
        return extract_json(text)


def score_empty_room(image_path, floorplan_path):
    """Grade a generated empty-room photo against the floor plan.

    Returns {"structure": float, "emptiness": float, "total": float, "issues": [...]}.
    """
    prompt = f"""You are grading a generated interior photo (image 1) against a floor plan (image 2).

{CAMERA_CONVENTION}

Work in this order:

Step 1 — describe ONLY the photo, wall by wall (back wall, left wall, right wall):
what is on each wall (windows? fireplace? nothing?), and whether the geometry is
physically believable. Watch for broken geometry: walls or slabs protruding into
the room for no reason, a fireplace turned into a blank column, windows cut by
corners, ceiling/wall seams that don't line up, warped perspective.

Step 2 — read the floor plan: room shape/proportions and which wall holds each
FIXED feature (windows, fireplace, bay window, alcove...). Ignore every furniture
symbol — this stage wants the BARE room. Kitchen counters, cabinets, appliances,
rugs and shelves count as furniture too: do NOT require them and do NOT reward
them. Only walls, windows, and a fireplace/alcove are architecture here. Doors
should not be visible in the photo.

Step 3 — compare and give two integer scores 0-10:

"structure_score" — grades ONLY these three things: room shape/proportions,
windows (count and wall), and fireplace/bay window/alcove if the plan shows one.
Kitchen counters, cabinets, appliances (sink/stove/fridge), shelves and all other
plan items are FURNITURE for this grade: their absence is required, never an
issue — do not mention them at all.
  10 = shape, proportions and every visible fixed feature on the correct wall;
   7 = right shape, one feature slightly off (size/position on the same wall);
   4 = a fixed feature clearly on the wrong wall, missing, or wrong window count;
   1 = wrong room shape or impossible/broken geometry.
If window symbols on the plan are ambiguous, be lenient about window placement and
penalize only clear contradictions. A missing fireplace (when the plan shows one)
or broken geometry is NEVER above 4.

"emptiness_score" — is the room truly empty?
  10 = only walls, floor, ceiling, windows and built-in features (a fireplace is a
       built-in: it is ALLOWED and required if the plan shows one);
   7 = one or two small decor items (vase, plant, mantel objects);
   4 = curtains, rugs or several decor items;
   1 = actual furniture present (sofa, table, bed, shelves...).

Reply with ONLY this JSON:
{{"photo_walls": {{"back": "<what the photo's back wall shows>",
                   "left": "<left wall>", "right": "<right wall>"}},
  "geometry_ok": <true/false — false if anything is physically impossible or broken>,
  "plan_summary": "<one sentence: shape + which wall has which fixed feature>",
  "structure_score": <int 0-10>,
  "emptiness_score": <int 0-10>,
  "issues": ["<each concrete problem you saw, empty list if none>"]}}"""
    raw = _ask_json([image_path, floorplan_path], prompt)
    result = {
        "structure": _clamp(raw.get("structure_score")),
        "emptiness": _clamp(raw.get("emptiness_score")),
        "issues": list(raw.get("issues") or []),
        "plan_summary": raw.get("plan_summary", ""),
        "photo_walls": raw.get("photo_walls", {}),
        "geometry_ok": bool(raw.get("geometry_ok", True)),
    }
    if not result["geometry_ok"]:
        result["structure"] = min(result["structure"], 3.0)
    result["total"] = round(
        EMPTY_WEIGHTS["structure"] * result["structure"]
        + EMPTY_WEIGHTS["emptiness"] * result["emptiness"], 2)
    return result


def _score_placement(image_path, floorplan_path):
    """Item-by-item furniture audit; the numeric score is computed in code from
    the counts, so partial progress moves the score (a coarse 0-10 rubric kept
    scoring 'two problems left' and 'five problems left' identically)."""
    prompt = f"""You are auditing a furnished interior photo (image 1) against a floor plan
(image 2) that shows the intended furniture layout.

{CAMERA_CONVENTION}

Step 1 — from the floor plan, list every labeled furniture/feature item and which
wall/zone it belongs to (sofa, table, TV, bookshelf, fireplace...).

Step 2 — describe what furniture the photo actually shows, wall by wall.

Step 3 — give each plan item a status:
  "correct"       = present, on the plan's wall/zone, sensibly oriented and scaled;
  "misplaced"     = present but on the wrong wall/zone, badly oriented, or blocking
                    a window/door/walkway the plan keeps clear;
  "missing"       = not visible in the photo although its zone is visible;
  "behind_camera" = the plan puts it on the door's wall — it cannot be visible,
                    never penalize it (also use this for an item that would be
                    almost entirely out of frame).

Step 4 — list EXTRA furniture: pieces clearly visible in the photo that the plan
does not show anywhere (e.g. armchairs when the plan has none). Small decor
(books, plants, cushions, rugs, lamps) is NOT furniture — never list it.

Reply with ONLY this JSON:
{{"items": [{{"item": "<name>", "zone": "<wall/zone from the plan>", "status": "correct|misplaced|missing|behind_camera"}}],
  "extra_items": ["<each extra furniture piece>"],
  "issues": ["<each furniture problem, concrete and actionable>"],
  "correct": ["<each item that is already placed correctly>"]}}"""
    raw = _ask_json([image_path, floorplan_path], prompt)
    items = [i for i in (raw.get("items") or []) if isinstance(i, dict)]
    required = [i for i in items if i.get("status") != "behind_camera"]
    n_correct = sum(1 for i in required if i.get("status") == "correct")
    extras = list(raw.get("extra_items") or [])
    base = 10.0 * n_correct / len(required) if required else 0.0
    raw["placement_score"] = _clamp(base - 1.5 * len(extras))
    raw["placement_detail"] = {
        "correct": n_correct, "required": len(required), "extras": len(extras)}
    return raw


def _score_preservation(image_path, empty_room_path, allowed_additions=None):
    exception = ""
    if allowed_additions:
        exception = f"""
EXCEPTION: the intended design requires these built-in features: {", ".join(allowed_additions)}.
If one of them is present in image 1 but absent in image 2, that addition is
INTENTIONAL — do not count it as a change, do not set builtin_changed for it,
and do not list it as an issue. Every other architectural change still counts.
"""
    prompt = f"""Image 1 = a furnished room photo. Image 2 = the SAME room, empty, before
furnishing. Furniture aside, image 1 must show the identical room.
{exception}

Compare the ARCHITECTURE only (ignore furniture and small decor completely):
go wall by wall (back, left, right) and compare windows (count, size, position),
fireplace and other built-ins, floor material, ceiling, camera angle and framing.

"preservation_score" — integer 0-10:
  10 = same camera angle, walls, windows, fireplace/built-ins, floor and lighting;
       only furniture was added;
   7 = subtle drift (slightly different lighting, floor tone, or window trim);
   4 = a window, door or built-in moved, resized, APPEARED or DISAPPEARED
       (e.g. the empty room's fireplace is gone, or new windows exist);
   1 = different room or clearly changed architecture/camera.

Reply with ONLY this JSON:
{{"walls_before_after": {{"back": "<empty-room back wall vs photo back wall>",
                          "left": "<...>", "right": "<...>"}},
  "builtin_changed": <true/false — true if any window/fireplace/built-in appeared, disappeared, moved or resized>,
  "preservation_score": <int 0-10>,
  "issues": ["<each architectural change you found>"],
  "preserved": ["<each feature that is correctly unchanged>"]}}"""
    return _ask_json([image_path, empty_room_path], prompt)


def score_design(image_path, floorplan_path, empty_room_path):
    """Grade a furnished-room photo against the floor plan AND the empty-room reference.

    Two separate focused calls (placement vs. plan, preservation vs. empty room) —
    one call with all three images misses changes (e.g. a vanished fireplace).

    Returns {"placement": float, "preservation": float, "total": float,
             "issues": [...], "correct": [...]}.
    "correct" lists what is already right — the fix-edit prompt uses it as a
    do-not-touch list so later edits stop breaking things that already work.
    """
    p = _score_placement(image_path, floorplan_path)
    # fixtures the plan itself demands may legitimately APPEAR vs. the empty room:
    # a fireplace being repaired in, or wall-mounted items (TV screen, whiteboard)
    # that the preservation judge would otherwise flag as architecture changes
    WALL_FIXTURES = ("fireplace", "whiteboard", "white board", "screen", "wall-mounted", "tv")
    builtins = [i.get("item", "") for i in (p.get("items") or [])
                if isinstance(i, dict)
                and any(k in str(i.get("item", "")).lower() for k in WALL_FIXTURES)]
    q = _score_preservation(image_path, empty_room_path, allowed_additions=builtins or None)
    result = {
        "placement": _clamp(p.get("placement_score")),
        "placement_detail": p.get("placement_detail", {}),
        "preservation": _clamp(q.get("preservation_score")),
        "builtin_changed": bool(q.get("builtin_changed", False)),
        "issues": list(p.get("issues") or []) + list(q.get("issues") or []),
        "correct": list(p.get("correct") or []) + list(q.get("preserved") or []),
        "plan_items": list(p.get("items") or []),
        "walls_before_after": q.get("walls_before_after", {}),
    }
    if result["builtin_changed"]:
        result["preservation"] = min(result["preservation"], 4.0)
    result["total"] = round(
        DESIGN_WEIGHTS["placement"] * result["placement"]
        + DESIGN_WEIGHTS["preservation"] * result["preservation"], 2)
    return result


def pick_better_empty_room(floorplan_path, path_a, path_b):
    """Pairwise tiebreak when two candidates score about the same.

    Absolute 0-10 scores are noisy; a direct A/B comparison is more reliable.
    Returns path_a or path_b.
    """
    prompt = f"""Image 1 = floor plan. Image 2 = room photo A. Image 3 = room photo B.
Both photos try to show the same room from the plan, EMPTY (no furniture, no decor;
built-ins like a fireplace are allowed).

{CAMERA_CONVENTION}

Which photo is the better empty-room rendition of this floor plan? Judge structure
match first (shape, windows/fireplace on the correct walls, believable geometry),
then emptiness. Reply with ONLY this JSON: {{"winner": "A" or "B", "reason": "<one sentence>"}}"""
    try:
        raw = _ask_json([floorplan_path, path_a, path_b], prompt)
        winner = str(raw.get("winner", "A")).strip().upper()
        print(f"  tiebreak: {winner} — {raw.get('reason', '')}")
        return path_b if winner == "B" else path_a
    except Exception as e:  # judge glitch — keep the incumbent
        print(f"  tiebreak failed ({e}); keeping A")
        return path_a
