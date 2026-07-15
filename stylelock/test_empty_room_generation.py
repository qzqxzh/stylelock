from empty_room_stage import generate_best_empty_room

# floor plan -> empty room, best-of-N one-shot generations scored on
# structure + emptiness (no edit loop)
best_path, report = generate_best_empty_room(
    floorplan_path="img/floor_plan_1.png",
    out_dir="img/runs/empty_test",
    n_candidates=4,
)
print("best empty room:", best_path)
