from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from helpers import look_at_image, make_brain, look_at_images

def edit_plan_generator(fails, forbidden_present):
    prompt = ChatPromptTemplate.from_template("Failed checklist items: {fails}. Forbidden present: {forbidden_present}. Write ONE instruction that fixes only the failures above and explicitly states what needs to be preserved. Reply with only the instruction, no preamble. Be specific and concise on details.")
    chain = prompt | make_brain() | StrOutputParser()
    instruction = chain.invoke({"fails": fails, "forbidden_present": forbidden_present})
    return instruction

def empty_room_plan_generator_with_floorplan(floorplan_path):
    prompt = ChatPromptTemplate.from_template("""Floorplan image: {floorplan_path}. Write a prompt to image generation model to generate an empty room according to the floorplan. Reply with only the prompt, no preamble. Be specific and concise on structure of room like windows. AND WITHOUT ANY DOORS, FURNITURE, AND STORAGE. This should be an empty room without any decorations. Describe the room from the point of view from the doorway, but the door itself should not be included, do not mention in the prompt anything about the point of view, it is an information for you, not for the prompt.""")
    instruction = look_at_image(floorplan_path, prompt.format(floorplan_path=floorplan_path), max_tokens=10000)
    print(f"Instruction: {instruction}")
    return instruction

def edit_plan_generator_floorplan(fails, forbidden_present, floorplan_path, image_path):
    prompt = ChatPromptTemplate.from_template("""Failed checklist items: {fails}. Forbidden present: {forbidden_present}. Floor plan: {floorplan_path}. Empty room: {image_path} You write one clear image-editing prompt for a room image.
Inputs:
- A floor-plan image showing the intended furniture arrangement
- A room photo, which may be empty or already furnished
- Failed checklist items

Use the floor plan to understand where each furniture item should be placed, but never mention the floor plan in the final prompt. Describe the arrangement only through precise visual directions based on the room photo, such as left wall, right wall, foreground, back wall, center, facing left, or facing the camera.

Preserve the room's architecture, camera angle, perspective, lighting, and fixed features. Add, remove, move, or rotate furniture as needed. Keep the furniture realistic in scale and placement. don't include the furnitures which behind camera

Follow the failed checklist items and aim to fix every listed issue.
Output only one direct image-editing prompt. Do not mention the floor plan, checklist, input images, or your reasoning.

example:
Preserve the exact camera angle, perspective, fireplace, windows, walls, flooring, and lighting. Add a compact neutral-colored sofa along the left wall, extending from the foreground toward the back of the room, with the seats facing right. Place a low TV console against the right wall directly opposite the sofa, with the television facing left toward the seating area. Add a narrow rectangular coffee table in the center between the sofa and TV, aligned lengthwise toward the fireplace. Keep the fireplace and windows unobstructed, maintain realistic spacing and furniture scale, and remove or reposition any existing furniture that conflicts with this arrangement.
                                              """)
    instruction = look_at_images([floorplan_path, image_path], prompt.format(fails=fails, forbidden_present=forbidden_present, floorplan_path=floorplan_path, image_path = image_path), max_tokens=10000)
    chain = prompt | make_brain() | StrOutputParser()
    instruction = chain.invoke({"fails": fails, "forbidden_present": forbidden_present, "floorplan_path": floorplan_path, "image_path": image_path})
    return instruction