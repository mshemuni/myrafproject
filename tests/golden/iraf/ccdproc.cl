# IRAF 2.18.1 "ccdproc" outputs for the reference set. Run by make.py in a folder that has science.fits (16-bit
# unsigned), exposed.fits (the same with EXPTIME only), zero.fits, dark.fits, dark2.fits (the dark with EXPTIME only)
# and flat.fits (real).
noao
imred
ccdred
ccdred.logfile = "ccdproc.log"
ccdred.instrument = ""
ccdred.pixeltype = "real real"
ccdproc.fixpix = no
ccdproc.overscan = no
ccdproc.trim = no
ccdproc.ccdtype = ""
ccdproc.zero = "zero.fits"
ccdproc.dark = "dark.fits"
ccdproc.flat = "flat.fits"
ccdproc ("science.fits", output="zero_only.fits", zerocor=yes, darkcor=no, flatcor=no)
ccdproc ("science.fits", output="dark_only.fits", zerocor=no, darkcor=yes, flatcor=no)
ccdproc ("exposed.fits", output="dark_exptime.fits", zerocor=no, darkcor=yes, flatcor=no, dark="dark2.fits")
ccdproc ("exposed.fits", output="dark_mixed.fits", zerocor=no, darkcor=yes, flatcor=no)
ccdproc ("science.fits", output="flat_only.fits", zerocor=no, darkcor=no, flatcor=yes)
ccdproc ("science.fits", output="all.fits", zerocor=yes, darkcor=yes, flatcor=yes)
logout
