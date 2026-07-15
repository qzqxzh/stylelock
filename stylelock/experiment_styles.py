"""experiment_styles.py — same room, same floor plan, three interior styles.

Reuses floor plan 1's winning empty room and runs only the design stage with a
style description. Layout must stay identical (the placement judge still checks
it against the plan); only materials, colors and mood change.
"""
import json

from design_stage import design_from_floorplan

EMPTY = "img/runs/exp_fp1_default/final_empty_room.png"
FLOORPLAN = "img/floor_plan_1.png"

STYLES = {
    "scandinavian": "warm Scandinavian — light oak wood, wool and linen textiles, "
                    "cream, sage and soft gray tones, cozy and bright",
    "industrial": "dark industrial loft — black metal frames, brown leather, walnut "
                  "wood, charcoal and rust tones, moody lighting",
    "japandi": "japandi — low clean-lined wooden furniture, muted earth tones, "
               "beige and warm taupe, minimal and serene",
}

if __name__ == "__main__":
    results = {}
    for key, desc in STYLES.items():
        print(f"\n===== style: {key} =====")
        best_path, report = design_from_floorplan(
            EMPTY, FLOORPLAN,
            out_dir=f"img/runs/exp_style_{key}",
            n_candidates=2,
            max_fix_rounds=1,
            style=desc,
        )
        results[key] = {"style": desc, "best": best_path,
                        "placement": report["best"]["placement"],
                        "preservation": report["best"]["preservation"]}
    with open("img/runs/styles_summary.json", "w") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))
