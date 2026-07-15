"""empty_room_stage.py — floor plan → empty room, as best-of-N.

Instead of generating once and trying to repair with edits, generate several
one-shot candidates (different seeds / prompt variants), give each two scores
(structure vs. the plan, emptiness), and return the highest-scoring one.

Optionally, if the winner's structure is good but some decor slipped in, one
low-denoise cleanup edit is tried — and kept only if it scores better.
"""
import json
import os

from prompts import empty_room_prompt, EMPTY_ROOM_NEGATIVE
from run_edit import run_generate, run_edit
from scoring import score_empty_room, pick_better_empty_room
from srp_client import SRPError, log_run

DEFAULT_SEEDS = [101, 202, 303, 404, 505, 606]


def generate_best_empty_room(
    floorplan_path,
    out_dir="img/runs/empty",
    n_candidates=4,
    n_prompts=2,
    seeds=None,
    early_stop=(9, 9),            # (structure, emptiness) that ends the search early
    cleanup_edit=False,           # one guarded low-denoise decor-removal edit on the winner
    cleanup_threshold=(8, 8),     # try cleanup only if structure >= s and emptiness < e
    cleanup_denoise=0.35,
):
    """Returns (best_image_path, report_dict). Writes candidates + report into out_dir."""
    os.makedirs(out_dir, exist_ok=True)
    seeds = list(seeds or DEFAULT_SEEDS)

    prompts = []
    for v in range(min(n_prompts, n_candidates)):
        p = empty_room_prompt(floorplan_path, variant=v)
        print(f"[empty] prompt variant {v}: {p[:160]}...")
        prompts.append(p)

    candidates = []
    for i in range(n_candidates):
        seed = seeds[i % len(seeds)]
        prompt = prompts[i % len(prompts)]
        out_path = os.path.join(out_dir, f"empty_candidate_{i}_seed{seed}.png")
        print(f"[empty] generating candidate {i} (seed {seed}, prompt variant {i % len(prompts)})...")
        try:
            run_generate(prompt, out_path, seed=seed, negative_prompt=EMPTY_ROOM_NEGATIVE)
        except SRPError as e:
            print(f"[empty] candidate {i} failed to generate: {e}")
            continue
        scores = score_empty_room(out_path, floorplan_path)
        print(f"[empty] candidate {i}: structure {scores['structure']}, "
              f"emptiness {scores['emptiness']}, total {scores['total']} | issues: {scores['issues']}")
        candidates.append({"index": i, "seed": seed, "prompt_variant": i % len(prompts),
                           "path": out_path, **scores})
        log_run({"stage": "empty_candidate", "candidate": i, "seed": seed,
                 "structure": scores["structure"], "emptiness": scores["emptiness"],
                 "total": scores["total"], "image": out_path})
        if scores["structure"] >= early_stop[0] and scores["emptiness"] >= early_stop[1]:
            print(f"[empty] candidate {i} clears the early-stop bar, stopping the search.")
            break

    if not candidates:
        raise SRPError("all empty-room generations failed")

    ranked = sorted(candidates, key=lambda c: c["total"], reverse=True)
    best = ranked[0]
    # absolute scores are noisy — if the top two are close, ask for a direct A/B verdict
    if len(ranked) > 1 and ranked[0]["total"] - ranked[1]["total"] <= 0.75:
        winner_path = pick_better_empty_room(floorplan_path, ranked[0]["path"], ranked[1]["path"])
        best = ranked[0] if winner_path == ranked[0]["path"] else ranked[1]

    result = dict(best)
    result["cleanup_applied"] = False

    if (cleanup_edit
            and best["structure"] >= cleanup_threshold[0]
            and best["emptiness"] < cleanup_threshold[1]):
        cleaned_path = os.path.join(out_dir, "empty_best_cleaned.png")
        instruction = ("Remove every piece of furniture and every decorative item from the room "
                       "(objects, plants, rugs, curtains, wall art). Keep the walls, windows, "
                       "fireplace, floor, ceiling, colors, lighting and camera angle exactly unchanged. "
                       "The result must be a completely empty room.")
        print(f"[empty] winner is structurally good but not empty — trying cleanup edit...")
        try:
            run_edit(best["path"], instruction, cleaned_path,
                     seed=best["seed"], denoising_strength=cleanup_denoise,
                     negative_prompt=EMPTY_ROOM_NEGATIVE)
            cleaned_scores = score_empty_room(cleaned_path, floorplan_path)
            print(f"[empty] cleaned: structure {cleaned_scores['structure']}, "
                  f"emptiness {cleaned_scores['emptiness']}, total {cleaned_scores['total']}")
            # keep the edit only if it did not cost structure and improved the total
            if (cleaned_scores["total"] > best["total"]
                    and cleaned_scores["structure"] >= best["structure"] - 1):
                result = {**best, **cleaned_scores, "path": cleaned_path, "cleanup_applied": True}
            else:
                print("[empty] cleanup made things worse — discarded.")
        except SRPError as e:
            print(f"[empty] cleanup edit failed: {e}")

    report = {
        "floorplan": floorplan_path,
        "settings": {"n_candidates": n_candidates, "n_prompts": len(prompts),
                     "early_stop": list(early_stop), "cleanup_edit": cleanup_edit},
        "prompts": prompts,
        "candidates": candidates,
        "best": result,
    }
    with open(os.path.join(out_dir, "empty_stage_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(f"[empty] BEST: {result['path']} (structure {result['structure']}, "
          f"emptiness {result['emptiness']}, total {result['total']})")
    return result["path"], report
