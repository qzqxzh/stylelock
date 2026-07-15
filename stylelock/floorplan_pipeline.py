"""floorplan_pipeline.py — end-to-end: floor plan → empty room → furnished design.

Usage:
    python floorplan_pipeline.py img/floor_plan_1.png

or from code:
    from floorplan_pipeline import run_pipeline
    final_path, report = run_pipeline("img/floor_plan_1.png")

Every run writes into its own folder img/runs/<name>/ :
    empty_candidate_*.png     all empty-room candidates + their scores
    furnish_candidate_*.png   initial furnished candidates
    fix_round_*.png           targeted fix edits (if any were needed)
    final_empty_room.png      winning empty room
    final_design.png          winning design
    pipeline_report.json      every score, prompt and decision
"""
import json
import os
import shutil
import sys
import time

from empty_room_stage import generate_best_empty_room
from design_stage import design_from_floorplan


def run_pipeline(
    floorplan_path,
    run_name=None,
    runs_root="img/runs",
    # empty-room stage
    n_empty_candidates=4,
    empty_early_stop=(9, 9),
    cleanup_edit=False,
    # design stage
    n_furnish_candidates=2,
    max_fix_rounds=2,
    furnish_denoise=0.55,
    fix_denoise=0.4,
    design_accept=(9, 9),
    style=None,
):
    run_name = run_name or time.strftime("run_%Y%m%d_%H%M%S")
    out_dir = os.path.join(runs_root, run_name)
    os.makedirs(out_dir, exist_ok=True)
    print(f"=== stylelock floor-plan pipeline → {out_dir} ===")

    t0 = time.time()
    empty_path, empty_report = generate_best_empty_room(
        floorplan_path,
        out_dir=out_dir,
        n_candidates=n_empty_candidates,
        early_stop=empty_early_stop,
        cleanup_edit=cleanup_edit,
    )
    final_empty = os.path.join(out_dir, "final_empty_room.png")
    shutil.copyfile(empty_path, final_empty)

    design_path, design_report = design_from_floorplan(
        final_empty,
        floorplan_path,
        out_dir=out_dir,
        n_candidates=n_furnish_candidates,
        max_fix_rounds=max_fix_rounds,
        furnish_denoise=furnish_denoise,
        fix_denoise=fix_denoise,
        accept=design_accept,
        style=style,
    )
    final_design = os.path.join(out_dir, "final_design.png")
    shutil.copyfile(design_path, final_design)

    report = {
        "floorplan": floorplan_path,
        "final_empty_room": final_empty,
        "final_design": final_design,
        "elapsed_seconds": round(time.time() - t0, 1),
        "empty_stage": empty_report,
        "design_stage": design_report,
    }
    with open(os.path.join(out_dir, "pipeline_report.json"), "w") as f:
        json.dump(report, f, indent=2)

    b_e, b_d = empty_report["best"], design_report["best"]
    print(f"""
=== pipeline done in {report['elapsed_seconds']}s ===
empty room : structure {b_e['structure']} / emptiness {b_e['emptiness']}  → {final_empty}
design     : placement {b_d['placement']} / preservation {b_d['preservation']}  → {final_design}
report     : {os.path.join(out_dir, 'pipeline_report.json')}""")
    return final_design, report


if __name__ == "__main__":
    fp = sys.argv[1] if len(sys.argv) > 1 else "img/floor_plan_1.png"
    run_pipeline(fp)
