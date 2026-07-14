from run_edit import run_empty_room_generation_with_floorplan
from edit_plan_generator import empty_room_plan_generator_with_floorplan

def generate_image_emptyroom(floorplan_path, out_path):
    instruction = empty_room_plan_generator_with_floorplan(floorplan_path)
    result = run_empty_room_generation_with_floorplan(instruction, out_path)
    return result