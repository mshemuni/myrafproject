# IRAF 2.18.1 "combine" outputs for the reference set. Run by make.py in a folder that has the inputs
# (r1..r7.fits real, s1..s7.fits 16-bit integer, w1..w7.fits the same as real numbers, m1..m7.fits their masks;
# a1..a12.fits with stars, c1..c12.fits the same with another sky each, b1..b12.fits their masks) and cases.txt.
# Parameters not given here have IRAF's defaults (mclip=yes, sigscale=0.1, grow=0, weight none).
string cname, cimages, creject, cscale, cmethod, cmask, czero
int clow, chigh, ckeep
real clsig, chsig, cblank
noao
imred
ccdred
ccdred.logfile = "combine.log"
ccdred.instrument = ""
ccdred.pixeltype = "real real"
for (i = 1; i <= 7; i += 1)
    imcopy ("m"//i//".fits", "m"//i//".pl", verbose=no)
for (i = 1; i <= 12; i += 1)
    imcopy ("b"//i//".fits", "b"//i//".pl", verbose=no)

list = "cases.txt"
while (fscan (list, cname, cimages, creject, cscale, cmethod, cmask, clow, chigh, ckeep, clsig, chsig, cblank, czero) != EOF) {
    if (cmethod == "sum")          # ccdred's combine has no sum: imcombine of images.immatch
        imcombine ("@"//cimages//".lis", cname//".fits", combine="sum", reject=creject, scale=cscale, zero=czero, outtype="real", masktype=cmask, maskvalue="0", expname="exptime", nlow=clow, nhigh=chigh, nkeep=ckeep, lsigma=clsig, hsigma=chsig, blank=cblank, logfile="sum.log")
    else
        combine ("@"//cimages//".lis", cname//".fits", combine=cmethod, reject=creject, scale=cscale, zero=czero, outtype="real", masktype=cmask, maskvalue=0, ccdtype="", subsets=no, nlow=clow, nhigh=chigh, nkeep=ckeep, lsigma=clsig, hsigma=chsig, blank=cblank)
}

# The three presets as they are, except for what needs the headers of a real camera.
for (i = 1; i <= 2; i += 1) {
    if (i == 1)
        s1 = "real"
    else
        s1 = "short"
    zerocombine ("@"//s1//".lis", output="zerocombine_"//s1//".fits", ccdtype="", process=no)
    darkcombine ("@"//s1//".lis", output="darkcombine_"//s1//".fits", ccdtype="", process=no)
    flatcombine ("@"//s1//".lis", output="flatcombine_"//s1//".fits", ccdtype="", process=no, subsets=no)
}
logout
