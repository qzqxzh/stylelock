"""prompts.py — builds generation/edit instructions for the floor-plan pipeline.

All builders LOOK at the actual images (floor plan / room photo) and return one
plain-text instruction for the image model. The old edit_plan_generator_floorplan
built the instruction with a text-only LLM that could not see the images — that is
why layouts drifted from the plan; every builder here goes through vision.
"""
from helpers import look_at_image, look_at_images
from scoring import CAMERA_CONVENTION

# Passed as negative_prompt to the image API during empty-room generation.
EMPTY_ROOM_NEGATIVE = (
    "furniture, sofa, couch, chair, table, bed, shelf, bookshelf, cabinet, TV, "
    "rug, carpet, curtains, plants, artwork, paintings, lamp, chandelier, "
    "decorations, clutter, people, door, text, watermark, blurry, distorted geometry"
)

# Negative prompt for furnish/fix edits: we fight geometry breakage, not content.
DESIGN_NEGATIVE = (
    "warped walls, extra windows, extra doors, changed architecture, people, "
    "text, watermark, blurry, distorted geometry, fisheye"
)

PROMPT_STYLE_HINTS = [
    "",
    "Phrase it as one flowing photographic description (a single paragraph), "
    "mentioning the far wall first, then the side walls.",
]


def empty_room_prompt(floorplan_path, variant=0):
    """Write a text-to-image prompt for the bare room shown in a floor plan.

    variant > 0 re-asks with a different phrasing hint and temperature, giving
    prompt diversity across best-of-N candidates.
    """
    hint = PROMPT_STYLE_HINTS[variant % len(PROMPT_STYLE_HINTS)]
    meta = f"""This image is a floor plan. Write ONE text-to-image prompt that will make an
image model generate a photo of this room COMPLETELY EMPTY.

{CAMERA_CONVENTION}
Describe the room as seen by that camera. Do not mention the floor plan, the door,
or the camera convention in the prompt itself.

The prompt must:
- start with: "Photorealistic wide-angle interior photograph of a completely empty room."
- give the room's shape and rough proportions in feet (read them off the plan);
- place every FIXED architectural feature (windows, fireplace, bay window, alcove)
  on a specific wall: the back wall, the left wall, or the right wall. Count the
  windows on the plan carefully and state the exact number and which wall each is on;
- say a fireplace is a built-in brick/stone fireplace if the plan shows one;
- ignore ALL furniture symbols on the plan — including kitchen counters, cabinets
  and appliances — the room must be empty: state clearly "completely empty room,
  bare walls, bare floor, no furniture, no cabinets, no appliances, no curtains,
  no rugs, no plants, no wall art, no doors visible";
- finish with neutral finishes and light: "plain white walls, light wood floor,
  soft natural daylight, eye-level view".
{hint}
Reply with ONLY the prompt text."""
    temperature = 0 if variant == 0 else 0.7
    prompt = look_at_image(floorplan_path, meta, max_tokens=2000, temperature=temperature)
    return prompt.strip().strip('"')


def furnish_instruction(floorplan_path, empty_room_path, style=None):
    """Write the image-EDIT instruction that furnishes the empty room per the plan.

    style: optional interior-style description (e.g. "warm Scandinavian: light oak,
    wool, cream tones") — changes materials/colors, never the layout.
    """
    style_rule = ""
    if style:
        style_rule = (f"\n- Every furniture piece must follow this interior style: {style}. "
                      f"Describe concrete materials and colors typical for that style, but keep "
                      f"every item on the wall/zone the layout dictates;")
    meta = f"""Image 1 = a floor plan with a furniture layout. Image 2 = a photo of that room, empty.

Write ONE image-editing instruction that adds the floor plan's furniture to the photo.

{CAMERA_CONVENTION}

Rules for the instruction you write:{style_rule}
- Begin with: "Keep the exact camera angle, room shape, walls, windows, fireplace,
  floor and lighting unchanged." (adapt the feature list to what the photo shows);
- Then add each furniture item labeled on the plan, one by one, with its wall/zone
  and orientation expressed relative to the photo (left wall, right wall, back wall,
  center, foreground; facing the camera, facing left...). Use realistic sizes;
- Items the plan puts on the wall behind the camera: leave them out entirely;
- Say the TV goes on/against its wall if the plan shows a TV area, and that seating
  faces what the plan points it at;
- End with: "Do not add any furniture or decor that is not listed. Keep all windows,
  the fireplace and walkways unobstructed."
- Never mention the floor plan, checklists, or these instructions.

Reply with ONLY the instruction."""
    return look_at_images([floorplan_path, empty_room_path], meta, max_tokens=2000).strip().strip('"')


def fix_instruction(issues, correct, floorplan_path, image_path):
    """Write a minimal, targeted edit instruction that fixes only `issues`.

    `correct` (what the judge says is already right) becomes an explicit
    do-not-touch list, so a fix round stops breaking things that already work.
    """
    issues_text = "\n".join(f"- {i}" for i in issues) or "- (none)"
    correct_text = "\n".join(f"- {c}" for c in correct) or "- (nothing confirmed yet)"
    meta = f"""Image 1 = a floor plan with the intended furniture layout. Image 2 = the current
photo of the room, already furnished but with problems.

Problems found by a reviewer (fix ONLY these):
{issues_text}

Already correct (must stay EXACTLY as it is):
{correct_text}

{CAMERA_CONVENTION}

Write ONE short image-editing instruction that fixes only the listed problems with
the smallest possible change, expressed relative to the photo (left/right/back wall,
center, foreground). Look at the floor plan to know where a misplaced or missing
item belongs, but never mention the floor plan.

The instruction must:
- start with: "Keep the camera angle, room architecture, windows, fireplace, floor,
  lighting and all correctly placed furniture unchanged.";
- make at most 3 changes (the most important problems first);
- not introduce any new furniture or decor beyond what the problems require.

Reply with ONLY the instruction."""
    return look_at_images([floorplan_path, image_path], meta, max_tokens=1500).strip().strip('"')
