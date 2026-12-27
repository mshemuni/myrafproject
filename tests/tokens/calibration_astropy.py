from pathlib import Path

import astropy.units as u
import numpy as np
from ccdproc import ImageFileCollection, ccd_process, combine

night = ImageFileCollection("night", glob_include="*.fits")
exposure = {"exposure_key": "EXPTIME", "exposure_unit": u.s, "dark_scale": True}


def images(kind, **corrections):
    return [ccd_process(image, **corrections) for image in night.ccds(imagetyp=kind, ccd_kwargs={"unit": "adu"})]


def average(images, **options):
    return combine(images, sigma_clip=True, sigma_clip_low_thresh=3, sigma_clip_high_thresh=3, **options)


zero = average(images("zero"))
dark = average(images("dark", master_bias=zero))
dark.meta["EXPTIME"] = 120.0
flat = average(images("flat", master_bias=zero, dark_frame=dark, **exposure), scale=lambda data: 1 / np.median(data))
Path("master").mkdir()
for name, image in (("zero", zero), ("dark", dark), ("flat", flat)):
    image.write(f"master/{name}.fits")
Path("reduced").mkdir()
names = night.files_filtered(imagetyp="object")
for name, image in zip(names, images("object", master_bias=zero, dark_frame=dark, master_flat=flat, **exposure)):
    image.data = image.data.astype("float32")
    image.write(Path("reduced") / name)
print(len(names), "images in reduced")
