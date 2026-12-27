from pathlib import Path

import astropy.units as u
import numpy as np
from astropy.coordinates import EarthLocation, SkyCoord
from astropy.io import fits
from astropy.table import Table
from astropy.time import Time
from photutils.aperture import ApertureStats, CircularAnnulus, CircularAperture, aperture_photometry
from photutils.centroids import centroid_com, centroid_sources

site = EarthLocation(lat=36.82 * u.deg, lon=30.34 * u.deg, height=2500 * u.m)
target = SkyCoord("20:20:00 +04:38:00", unit=(u.hourangle, u.deg))
x, y = [75, 80], [28, 82]
rows = []
for path in sorted(Path("reduced").glob("*.fits")):
    data, header = fits.getdata(path, header=True)
    x, y = centroid_sources(data - np.median(data), x, y, box_size=11, centroid_func=centroid_com)
    aperture = CircularAperture(np.transpose((x, y)), r=5)
    sky = ApertureStats(data, CircularAnnulus(aperture.positions, r_in=10, r_out=20)).median
    flux = aperture_photometry(data, aperture)["aperture_sum"] - sky * aperture.area
    middle = Time(header["DATE-OBS"], scale="utc", location=site) + header["EXPTIME"] / 2 * u.s
    bjd = middle.tdb + middle.light_travel_time(target)
    rows.append((bjd.jd, -2.5 * np.log10(flux[0] / flux[1])))
curve = Table(rows=rows, names=("bjd", "dmag"))
curve["bjd"].info.format = ".5f"
curve["dmag"].info.format = ".3f"
curve.write("curve.csv")
print(curve)
