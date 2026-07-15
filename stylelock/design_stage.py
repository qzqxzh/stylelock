"""design_stage.py — empty room → furnished design that follows the floor plan.

Fixes for the two failure modes of the old edit loop:

1. "the edit breaks something that already worked"
   - every edit is written to its OWN file, and the best version is re-selected
     by score across all versions — a bad edit can never overwrite a good image
     (the old loop reused one out_path, so 'best' pointed at a file whose content
     the next edit had already destroyed);
   - every fix edit starts FROM the current best image, not from the latest edit;
   - fix edits run at lower denoising strength than the initial furnishing pass.

2. "the edit deviates from the floor plan"
   - the instruction writer actually SEES the floor plan and the current photo
     (the old one threw the vision result away and used a text-only LLM);
   - fix instructions are minimal: fix the top issues only, with an explicit
     do-not-touch list built from what the judge confirmed correct;
   - the judge scores placement against the floor plan every round, so a
     deviating edit loses to the incumbent and is simply not kept.
"""
import json
import os

from prompts import furnish_instruction, fix_instruction, DESIGN_NEGATIVE
from run_edit import run_edit
from scoring import score_design
from srp_client import SRPError, log_run

FURNISH_SEEDS = [42, 777, 1234]


def furnish_room(
    empty_room_path,
    floorplan_path,
    out_dir="img/runs/design",
    n_candidates=2,
    seeds=None,
    furnish_denoise=0.55,
    style=None,
):
    """Initial furnishing pass, best-of-N. Returns (best_candidate_dict, all_candidates)."""
    os.makedirs(out_dir, exist_ok=True)
    seeds = list(seeds or FURNISH_SEEDS)

    instruction = furnish_instruction(floorplan_path, empty_room_path, style=style)
    print(f"[design] furnish instruction: {instruction[:200]}...")

    candidates = []
    for i in range(n_candidates):
        seed = seeds[i % len(seeds)]
        out_path = os.path.join(out_dir, f"furnish_candidate_{i}_seed{seed}.png")
        print(f"[design] furnishing candidate {i} (seed {seed}, denoise {furnish_denoise})...")
        try:
            run_edit(empty_room_path, instruction, out_path,
                     seed=seed, denoising_strength=furnish_denoise,
                     negative_prompt=DESIGN_NEGATIVE)
        except SRPError as e:
            print(f"[design] furnish candidate {i} failed: {e}")
            continue
        scores = score_design(out_path, floorplan_path, empty_room_path)
        print(f"[design] candidate {i}: placement {scores['placement']}, "
              f"preservation {scores['preservation']}, total {scores['total']}")
        print(f"[design]   issues: {scores['issues']}")
        candidates.append({"round": 0, "candidate": i, "seed": seed, "path": out_path,
                           "instruction": instruction, **scores})
        log_run({"stage": "furnish_candidate", "candidate": i, "seed": seed,
                 "placement": scores["placement"], "preservation": scores["preservation"],
                 "total": scores["total"], "image": out_path})

    if not candidates:
        raise SRPError("all furnish edits failed")
    best = max(candidates, key=lambda c: c["total"])
    return best, candidates


def refine_design(
    best,
    floorplan_path,
    empty_room_path,
    out_dir="img/runs/design",
    max_rounds=2,
    fix_denoise=0.4,
    accept=(9, 9),                # (placement, preservation) that counts as done
    fix_seeds=(4242, 5151, 6161),
):
    """Targeted fix rounds. Each round edits the CURRENT BEST image into a new file;
    the result replaces the best only if it scores higher. Returns (best, history)."""
    history = []
    for r in range(1, max_rounds + 1):
        if best["placement"] >= accept[0] and best["preservation"] >= accept[1]:
            print(f"[design] accepted at placement {best['placement']} / "
                  f"preservation {best['preservation']} — no more edits.")
            break
        if not best["issues"]:
            print("[design] no actionable issues reported — stopping.")
            break

        # top-3 issues only: small targeted edits drift less
        instruction = fix_instruction(best["issues"][:3], best["correct"],
                                      floorplan_path, best["path"])
        print(f"[design] fix round {r}: {instruction[:200]}...")
        out_path = os.path.join(out_dir, f"fix_round_{r}.png")
        seed = fix_seeds[(r - 1) % len(fix_seeds)]
        try:
            run_edit(best["path"], instruction, out_path,
                     seed=seed, denoising_strength=fix_denoise,
                     negative_prompt=DESIGN_NEGATIVE)
        except SRPError as e:
            print(f"[design] fix round {r} failed: {e}")
            continue
        scores = score_design(out_path, floorplan_path, empty_room_path)
        print(f"[design] round {r}: placement {scores['placement']}, "
              f"preservation {scores['preservation']}, total {scores['total']} "
              f"(best so far {best['total']})")
        entry = {"round": r, "seed": seed, "path": out_path,
                 "instruction": instruction, **scores}
        history.append(entry)
        log_run({"stage": "fix_round", "round": r,
                 "placement": scores["placement"], "preservation": scores["preservation"],
                 "total": scores["total"], "image": out_path})
        if scores["total"] > best["total"]:
            print(f"[design] round {r} becomes the new best.")
            best = entry
        else:
            print(f"[design] round {r} did not improve — keeping previous best.")
    return best, history


def design_from_floorplan(
    empty_room_path,
    floorplan_path,
    out_dir="img/runs/design",
    n_candidates=2,
    max_fix_rounds=2,
    furnish_denoise=0.55,
    fix_denoise=0.4,
    accept=(9, 9),
    seeds=None,
    style=None,
):
    """Full design stage. Returns (best_image_path, report_dict)."""
    os.makedirs(out_dir, exist_ok=True)
    best, candidates = furnish_room(empty_room_path, floorplan_path, out_dir,
                                    n_candidates=n_candidates, seeds=seeds,
                                    furnish_denoise=furnish_denoise, style=style)
    best, history = refine_design(best, floorplan_path, empty_room_path, out_dir,
                                  max_rounds=max_fix_rounds, fix_denoise=fix_denoise,
                                  accept=accept)
    report = {
        "floorplan": floorplan_path,
        "empty_room": empty_room_path,
        "settings": {"n_candidates": n_candidates, "max_fix_rounds": max_fix_rounds,
                     "furnish_denoise": furnish_denoise, "fix_denoise": fix_denoise,
                     "accept": list(accept), "style": style},
        "furnish_candidates": candidates,
        "fix_history": history,
        "best": best,
    }
    with open(os.path.join(out_dir, "design_stage_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(f"[design] BEST: {best['path']} (placement {best['placement']}, "
          f"preservation {best['preservation']}, total {best['total']})")
    return best["path"], report
