# IRAF 2.18.1 "psfmeasure" outputs for the reference set. Run by make.py in a folder that has stars.fits, stars.cur (a mark
# on each star, counted from 1) and quit.cur. Parameters not given here have IRAF's defaults.
noao
obsutil
psfmeasure ("stars.fits", coords="markall", wcs="logical", display=no, size="FWHM", logfile="stars.log", imagecur="stars.cur", graphcur="quit.cur")
logout
