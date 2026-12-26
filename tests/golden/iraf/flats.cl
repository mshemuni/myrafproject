# IRAF 2.18.1 "flatcombine" outputs for the reference set, of flats that it corrects first. Run by make.py in a folder
# that has zero.fits, a1..a5.fits and b1..b5.fits (the same raw flats, 16-bit unsigned: ccdproc changes them in place)
# and n1..n5.fits (these flats without the zero, brought to a mean of 1: nothing is left to correct).
noao
imred
ccdred
ccdred.logfile = "flats.log"
ccdred.instrument = ""
ccdred.pixeltype = "real real"
ccdproc.fixpix = no
ccdproc.overscan = no
ccdproc.trim = no
ccdproc.zerocor = yes
ccdproc.darkcor = no
ccdproc.flatcor = no
ccdproc.zero = "zero.fits"
flatcombine ("@a.lis", output="minreplace_1.fits", process=yes, subsets=no)
ccdproc.minreplace = 400.
flatcombine ("@b.lis", output="minreplace_400.fits", process=yes, subsets=no)
ccdproc.minreplace = 1.
ccdproc.zerocor = no
flatcombine ("@n.lis", output="normalised.fits", process=yes, subsets=no)
logout
