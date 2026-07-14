import srp_client as api
from helpers import look_at_image
print("image service:", api.health())
fid = api.upload("img/test_output_empty1.png")                 # put any test image next to this file
#res, path = api.edit_image("make the background a soft solid light-gray", [fid],
#    out_path="smoke_out.png", seed=42, denoising_strength=0.5,
#    metadata={"experiment_id": "smoke"})   # metadata is optional
print("vision says:", look_at_image("smoke_out.png", "Describe the background in 8 words."))