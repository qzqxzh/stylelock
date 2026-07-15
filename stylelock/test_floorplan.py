from design_stage import design_from_floorplan

# empty room photo + floor plan -> furnished design
# (multi-candidate furnish, then targeted fix edits that can't regress)
best_path, report = design_from_floorplan(
    empty_room_path="img/emptyroom.png",
    floorplan_path="img/floor_plan_1.png",
    out_dir="img/runs/design_test",
)
print("best design:", best_path)
