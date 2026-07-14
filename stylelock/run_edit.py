import srp_client as api  

def run_edit(image_path, instruction, out_path, seed=42, denoising_strength=0.5):
    file_id = api.upload(image_path)

    res, path = api.edit_image(
        instruction, [file_id],
        out_path=out_path,
        seed=seed,
        denoising_strength=denoising_strength,
    )

    api.log_run({
        "input": image_path,
        "output": out_path,
        "instruction": instruction,
        "seed": seed,
        "denoising_strength": denoising_strength,
    })
    return path

def run_edit_with_floorplan(image_path, instruction, out_path, seed=42, denoising_strength=0.5):
    file_id = api.upload(image_path)

    res, path = api.edit_image(
        instruction, [file_id],
        out_path=out_path,
        seed=seed,
        denoising_strength=denoising_strength,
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

    res, path = api.generate_image(
        instruction,
        out_path=out_path,
        seed=seed,
    )

    api.log_run({
        "output": out_path,
        "instruction": instruction,
        "seed": seed,
    })
    return path