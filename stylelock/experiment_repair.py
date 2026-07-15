"""experiment_repair.py — stress-tests for the two mechanisms the happy path skips.

1. repair: take the OLD flawed furnished output (made by the previous pipeline:
   no TV, extra armchairs, wrapped sofa) and run the new targeted fix loop on it.
   Success = scores go up across rounds and NEVER end below the start (the
   regression-proof guarantee), without drifting from the floor plan.

2. spread: generate 4 fresh empty-room candidates with early-stop disabled, to
   see the real score spread and confirm the judge separates good from bad ones.
   If the winner isn't perfectly empty, also exercises the guarded cleanup edit.
"""
import json
import sys

from design_stage import refine_design
from empty_room_stage import generate_best_empty_room
from scoring import score_design


def repair_old_design():
    out_dir = "img/runs/exp_repair"
    flawed = "img/stylelock_floorplan_output.png"     # old pipeline's design output
    empty_ref = "img/stylelock_output.png"            # the empty room it was made from
    floorplan = "img/floor_plan_1.png"

    import os
    os.makedirs(out_dir, exist_ok=True)
    start = score_design(flawed, floorplan, empty_ref)
    start.update({"round": 0, "path": flawed, "seed": None, "instruction": None})
    print(f"[repair] start: placement {start['placement']}, preservation {start['preservation']}, "
          f"total {start['total']}")
    print(f"[repair] issues: {start['issues']}")

    best, history = refine_design(
        start, floorplan, empty_ref,
        out_dir=out_dir,
        max_rounds=3,
        fix_denoise=0.4,
        accept=(9, 9),
    )
    report = {"start": start, "history": history, "best": best}
    with open(f"{out_dir}/repair_report.json", "w") as f:
        json.dump(report, f, indent=2)
    print(f"[repair] finished: best is round {best['round']} with total {best['total']} "
          f"(started at {start['total']})")
    return report


def empty_candidate_spread():
    best_path, report = generate_best_empty_room(
        "img/floor_plan_1.png",
        out_dir="img/runs/exp_spread",
        n_candidates=4,
        early_stop=(11, 11),      # unreachable -> always generate all 4
        cleanup_edit=True,        # exercised only if the winner isn't fully empty
    )
    print("[spread] candidate totals:",
          [(c["index"], c["structure"], c["emptiness"], c["total"]) for c in report["candidates"]])
    return report


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("repair", "all"):
        repair_old_design()
    if which in ("spread", "all"):
        empty_candidate_spread()
