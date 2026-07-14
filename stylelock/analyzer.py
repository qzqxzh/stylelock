from helpers import extract_json, look_at_image, look_at_images
from json_to_text import checklist_to_text
from PIL import Image



def analyze(image_path, checklist):
    prompt = f"""
    grade an image against the checklist, returning which required items pass and which forbidden ones appear, give a true/false response for each checklist item.
    provide only the json output, no other text. the json should have the following structure:
    example:
    {{"required_pass": [true, false, ... N items], "forbidden_present": [true, false, ... M items], "fails": ["background is busy"]}}


checklist:\n{checklist_to_text(checklist)}
"""
    img = Image.open(image_path)
    img.save("img/tmp_img.jpg")
    text = look_at_image("img/tmp_img.jpg", prompt, max_tokens=10000)
    print(f"text {text}")
    result = extract_json(text)
    result["score"] = sum(result["required_pass"])
    print(f"analyze: score {result['score']}, required_pass {result['required_pass']}, forbidden_present {result['forbidden_present']}, fails {result['fails']}")   
    return result




def analyze_structure(image_path_1, image_path_2):
    prompt = f"""
    analyze the structure of two images and say changed or unchanged the structure of room after editing.
    provide only the json output, no other text. the json should have the following structure:
    example:
    {{"structure_changed": true}}
    true means the structure of the room has changed, false means it has not changed.
    """
    img1 = Image.open(image_path_1)
    img2 = Image.open(image_path_2)
    img1.save("img/tmp_img1.jpg")
    img2.save("img/tmp_img2.jpg")
    text = look_at_images(["img/tmp_img1.jpg", "img/tmp_img2.jpg"], prompt, max_tokens=10000)
    print(f"text {text}")

    result = extract_json(text)
    if result["structure_changed"] == True:
        result["score"] = 1
    else:
        result["score"] = 0
    print(f"analyze: score {result['score']}")   
    return result

def analyze_floorplan(image_path, floorplan_path, checklist):
    prompt = f"""
    check placements of furniture and decor in floor plan, and grade were all furniture placed correctly according to floor plan, returning which required items pass and which forbidden ones present, give a true/false response for each checklist item.
    provide only the json output, no other text. the json should have the following structure:
    example:
    {{"required_pass": [true, false, ... N items], "forbidden_present": [true, false, ... M items], "fails": ["background is busy"]}}

    checklist:\n{checklist_to_text(checklist)}
    """
    img1 = Image.open(image_path)
    img2 = Image.open(floorplan_path)
    img1.save("img/tmp_img_empty.jpg")
    img2.save("img/tmp_img_floorplan.jpg")
    text = look_at_images(["img/tmp_img_empty.jpg", "img/tmp_img_floorplan.jpg"], prompt, max_tokens=10000)
    print(f"text {text}")
    result = extract_json(text)
    result["score"] = sum(result["required_pass"])
    print(f"analyze: score {result['score']}, required_pass {result['required_pass']}, forbidden_present {result['forbidden_present']}, fails {result['fails']}")   
    return result