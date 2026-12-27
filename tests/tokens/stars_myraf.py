from myraflib import Fits
from myraflib.tables import compact

image = Fits.from_path("reduced/object-00.fits")
table = image.photometry(image.daofind(fwhm=5, threshold=10), apertures=5, calgorithm="centroid", itime="EXPTIME")
print(compact(table[table["flag"] == ""], limit=5))
