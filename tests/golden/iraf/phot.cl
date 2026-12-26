# IRAF 2.18.1 "phot" outputs for the reference set. Run by make.py in a folder that has stars.fits and
# stars.coo (positions counted from 1). Parameters not given here have IRAF's defaults.
string calg, salg
noao
digiphot
apphot
datapars.itime = 30.
datapars.epadu = 2.
datapars.readnoise = 5.
centerpars.cbox = 5.
centerpars.maxshift = 1.
fitskypars.annulus = 9.
fitskypars.dannulus = 6.
photpars.apertures = "2.,3.5,6."
photpars.zmag = 25.
for (i = 1; i <= 2; i += 1) {
    calg = "none"
    if (i == 2)
        calg = "centroid"
    for (j = 1; j <= 4; j += 1) {
        salg = "mode"
        if (j == 2)
            salg = "median"
        if (j == 3)
            salg = "mean"
        if (j == 4)
            salg = "centroid"
        centerpars.calgorithm = calg
        fitskypars.salgorithm = salg
        phot ("stars.fits", "", coords="stars.coo", output=calg//"_"//salg//".mag", interactive=no, verify=no, update=no, verbose=no, wcsin="logical", wcsout="logical", cache=no)
        txdump (calg//"_"//salg//".mag", "ID,XCENTER,YCENTER,CIER,MSKY,STDEV,NSKY,SIER,RAPERT,SUM,AREA,FLUX,MAG,MERR,PIER", yes, headers=no, parameters=no, > calg//"_"//salg//".txt")
    }
}
# The same stars with some bad pixels: all above datamax.
centerpars.calgorithm = "none"
fitskypars.salgorithm = "mode"
datapars.datamax = 50000.
phot ("bad.fits", "", coords="stars.coo", output="bad.mag", interactive=no, verify=no, update=no, verbose=no, wcsin="logical", wcsout="logical", cache=no)
txdump ("bad.mag", "ID,MSKY,NSKY,RAPERT,SUM,AREA,FLUX,MAG,MERR,PIER", yes, headers=no, parameters=no, > "bad.txt")
datapars.datamax = INDEF
# The level of the first histogram alone: no pixels are clipped after it.
fitskypars.salgorithm = "centroid"
fitskypars.smaxiter = 0
phot ("stars.fits", "", coords="stars.coo", output="first.mag", interactive=no, verify=no, update=no, verbose=no, wcsin="logical", wcsout="logical", cache=no)
txdump ("first.mag", "ID,MSKY,STDEV,NSKY,SIER", yes, headers=no, parameters=no, > "first.txt")
logout
