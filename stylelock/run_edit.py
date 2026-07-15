import srp_client as api

def run_generate(instruction, out_path, seed=42, negative_prompt=""):
    res, path = api.generate_image(
        instruction,
        out_path=out_path,
        seed=seed,
        negative_prompt=negative_prompt,
    )
    api.log_run({
        "output": out_path,
        "instruction": instruction,
        "seed": seed,
    })
    return path

def run_edit(image_path, instruction, out_path, seed=42, denoising_strength=0.5, negative_prompt=""):
    file_id = api.upload(image_path)

    res, path = api.edit_image(
        instruction, [file_id],
        out_path=out_path,
        seed=seed,
        denoising_strength=denoising_strength,
        negative_prompt=negative_prompt,
    )

    api.log_run({
        "input": image_path,
        "output": out_path,
        "instruction": instruction,
        "seed": seed,
        "denoising_strength": denoising_strength,
    })
    return path


def run_empty_room_generation_with_floorplan(instruction, out_path, seed=42):
    return run_generate(instruction, out_path, seed=seed)
