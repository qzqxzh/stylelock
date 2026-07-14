from srp_client import generate_image, edit_image, upload
from helpers import look_at_image

def generate_image_emptyroom1(prompt, floorplan_path, image_path="img/5ed2be6eb0266ee0e43da9e1a36fb040.png", out_path="img/emptyroom.png"):
    floorplan_file_id = upload(floorplan_path)
    res, path = generate_image(
        prompt=f"""generate a image of empty room (not a floor plan) according to the floor plan without any furniture {floorplan_path}
        example:
        image of empty room: \n{look_at_image(image_path)}
        """,
        out_path="img/emptyroom.png",
    )
    return res, path

res, path = generate_image(
    prompt="make the room look more cozy and inviting, add a warm color palette and soft lighting",
    input_file_ids=[upload("img/floor_plan_1.png")],
    out_path="img/test_output_edit.png",
    )

#file_id = upload("img/test_output_empty1.png")
#res, path = edit_image(
 #   prompt="make the room look more cozy and inviting, add a warm color palette and soft lighting",
 #   input_file_ids=[file_id],
  #  out_path="img/test_output_edit.png",
 #   )