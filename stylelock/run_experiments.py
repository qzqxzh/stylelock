"""run_experiments.py — settings sweep for the floor-plan pipeline.

Each experiment is a named settings dict passed to run_pipeline. Results (scores,
timing, output paths) are collected into img/runs/experiments_summary.json.

Run one experiment:   python run_experiments.py exp_fp5_default
Run all:              python run_experiments.py all
List:                 python run_experiments.py
"""
import json
import os
import sys
import traceback

from floorplan_pipeline import run_pipeline

EXPERIMENTS = {
    # baseline settings on the simple rectangular plan
    "exp_fp1_default": {
        "floorplan_path": "img/floor_plan_1.png",
    },
    # complex geometry: angled corner walls + bay window area
    "exp_fp5_default": {
        "floorplan_path": "img/floor_plan_5.png",
    },
    # cleanup edit allowed on the empty-room winner
    "exp_fp1_cleanup": {
        "floorplan_path": "img/floor_plan_1.png",
        "cleanup_edit": True,
        "n_empty_candidates": 3,
    },
    # cheaper: fewer candidates, no fix rounds (is best-of-N alone enough?)
    "exp_fp1_light": {
        "floorplan_path": "img/floor_plan_1.png",
        "n_empty_candidates": 2,
        "n_furnish_candidates": 1,
        "max_fix_rounds": 1,
    },
    # bedroom plan, sparse labeling
    "exp_fp3_default": {
        "floorplan_path": "img/floor_plan_3.png",
        "n_empty_candidates": 3,
    },
    # unlabeled architectural plan — items must be inferred from symbols
    "exp_fp2_default": {
        "floorplan_path": "img/floor_plan_2.png",
    },
    # two sofas + two chairs, fireplace on the wall opposite the doors
    "exp_fp4_default": {
        "floorplan_path": "img/floor_plan_4.png",
    },
    # programmatically drawn plans (draw_floorplans.py) — no fireplaces, new room types
    "exp_fp6_bedroom": {
        "floorplan_path": "img/floor_plan_6.png",
    },
    "exp_fp7_kitchen": {
        "floorplan_path": "img/floor_plan_7.png",
    },
    "exp_fp8_office": {
        "floorplan_path": "img/floor_plan_8.png",
    },
    # special-use rooms for the slide deck
    "exp_fp9_meeting": {
        "floorplan_path": "img/floor_plan_9.png",
    },
    "exp_fp10_kids": {
        "floorplan_path": "img/floor_plan_10.png",
    },
    "exp_fp11_cafe": {
        "floorplan_path": "img/floor_plan_11.png",
    },
}

SUMMARY_PATH = "img/runs/experiments_summary.json"


def _load_summary():
    if os.path.exists(SUMMARY_PATH):
        with open(SUMMARY_PATH) as f:
            return json.load(f)
    return {}


def run_experiment(name):
    settings = dict(EXPERIMENTS[name])
    print(f"\n########## {name}: {settings} ##########")
    summary = _load_summary()
    try:
        final, report = run_pipeline(run_name=name, **settings)
        summary[name] = {
            "settings": {k: v for k, v in settings.items()},
            "final_design": final,
            "elapsed_seconds": report["elapsed_seconds"],
            "empty_best": {k: report["empty_stage"]["best"].get(k)
                           for k in ("structure", "emptiness", "total", "path", "cleanup_applied")},
            "empty_candidates": [
                {k: c.get(k) for k in ("index", "seed", "structure", "emptiness", "total")}
                for c in report["empty_stage"]["candidates"]],
            "design_best": {k: report["design_stage"]["best"].get(k)
                            for k in ("placement", "preservation", "total", "path", "round")},
            "design_rounds": [
                {k: c.get(k) for k in ("round", "candidate", "seed", "placement", "preservation", "total")}
                for c in (report["design_stage"]["furnish_candidates"]
                          + report["design_stage"]["fix_history"])],
        }
    except Exception as e:
        summary[name] = {"error": f"{type(e).__name__}: {e}"}
        traceback.print_exc()
    os.makedirs(os.path.dirname(SUMMARY_PATH), exist_ok=True)
    with open(SUMMARY_PATH, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nsummary updated → {SUMMARY_PATH}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("experiments:", ", ".join(EXPERIMENTS))
    elif sys.argv[1] == "all":
        for name in EXPERIMENTS:
            run_experiment(name)
    else:
        for name in sys.argv[1:]:
            run_experiment(name)
