from analyzer import analyze, analyze_structure, analyze_floorplan
from edit_plan_generator import edit_plan_generator, edit_plan_generator_floorplan
from run_edit import run_edit, run_edit_with_floorplan
from helpers import look_at_image
from srp_client import log_run
from PIL import Image


def stylelock_floorplan(image_path, floorplan_path, checklist2, max_edits=3, out_path="img/stylelock_floorplan_output.png"):
    calls = 0
    first_image_path = image_path
    analyze_results = analyze_floorplan(image_path, floorplan_path, checklist2)
    best = (analyze_results["score"], image_path, floorplan_path, out_path)
    print(f"Initial score: {analyze_results['score']}, image: {image_path}")
    all_passed = sum(analyze_results["required_pass"]) == len(analyze_results["required_pass"]) 
    
    while calls < max_edits and not all_passed:
        plan = edit_plan_generator_floorplan(analyze_results["fails"], analyze_results["forbidden_present"], floorplan_path, image_path)
        print(f"Edit plan: {plan}")
        image_path = run_edit_with_floorplan(image_path, plan, out_path, seed=42, denoising_strength=0.5)
        calls += 1
        img = Image.open(image_path)
        img.save(f"img/floorplan_output_v{calls}.jpg")
        analyze_results = analyze_floorplan(image_path, floorplan_path, checklist2)
        all_passed = sum(analyze_results["required_pass"]) == len(analyze_results["required_pass"])
        analyze_results_structure = analyze_structure(image_path_1=first_image_path, image_path_2=image_path)
        if analyze_results_structure["score"] == 1:
            print(f"Structure changed after edit, reverting to previous best image: {best[1]}")
            image_path = best[1]
            analyze_results = analyze_floorplan(image_path, floorplan_path, checklist2)
        print(f"Structure analysis: {analyze_results_structure}")
        log_run({"round": calls, "score": analyze_results["score"], "image": image_path})
        if analyze_results["score"] > best[0]:
            best = (analyze_results["score"], image_path, floorplan_path, out_path)
        all_passed = sum(analyze_results["required_pass"]) == len(analyze_results["required_pass"])
        print(f"All passed: {all_passed}")
    return best[1]
