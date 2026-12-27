import numpy as np
from astropy.io import fits
from astropy.stats import sigma_clipped_stats
from photutils.aperture import ApertureStats, CircularAnnulus, CircularAperture, aperture_photometry
from photutils.detection import DAOStarFinder

data, header = fits.getdata("reduced/object-00.fits", header=True)
_, median, std = sigma_clipped_stats(data, sigma=3)
stars = DAOStarFinder(fwhm=5, threshold=10 * std)(data - median)
positions = np.transpose((stars["x_centroid"], stars["y_centroid"]))
aperture = CircularAperture(positions, r=5)
sky = ApertureStats(data, CircularAnnulus(positions, r_in=10, r_out=20)).median
table = aperture_photometry(data, aperture)
table["mag"] = 25 - 2.5 * np.log10((table["aperture_sum"] - sky * aperture.area) / header["EXPTIME"])
table.sort("mag")
for name in ("x_center", "y_center", "mag"):
    table[name].info.format = ".3f"
print(table["id", "x_center", "y_center", "mag"][:5])
