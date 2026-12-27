from astropy.table import Table
from myraflib import FitsArray

images = FitsArray.from_pattern("reduced/*.fits").set_timing(
    target="20:20:00 +04:38:00", location=(36.82, 30.34, 2500), save_to="timed")
table = images.photometry([(75, 28), (80, 82)], track=True, apertures=5, itime="EXPTIME", epadu="GAIN",
                          headers=["MY-BJD"])
variable, comparison = table[table["id"] == 1], table[table["id"] == 2]
curve = Table({"bjd": variable["MY-BJD_hea"], "dmag": variable["mag"].value - comparison["mag"].value})
curve["bjd"].info.format = ".5f"
curve["dmag"].info.format = ".3f"
curve.write("curve.csv")
print(curve)
