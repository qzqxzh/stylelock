from re_check_emptyroom import stylelock_emptyroom
from re_check_floorplan import stylelock_floorplan

stylelock_floorplan(image_path=stylelock_emptyroom(floorplan_path="img/floor_plan_1.png", checklist1="checklist1.json"), floorplan_path="img/floor_plan_1.png", checklist2="checklist2.json")