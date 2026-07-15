from empty_room_stage import generate_best_empty_room

# same as test_empty_room_generation, but with the guarded cleanup edit enabled:
# if the winner is structurally good yet not fully empty, one low-denoise
# decor-removal edit is tried and kept only if it scores better.
best_path, report = generate_best_empty_room(
    floorplan_path="img/floor_plan_1.png",
    out_dir="img/runs/empty_cleanup_test",
    n_candidates=4,
    cleanup_edit=True,
)
print("best empty room:", best_path)
