# IRAF 2.18.1 "imarith" and "imstatistics" outputs for the reference set. Run by make.py in a folder that has
# ra.fits, rb.fits (real) and sa.fits, sb.fits (16-bit integer).
images
string top, tname
for (i = 1; i <= 4; i += 1) {
    top = "+"
    tname = "add"
    if (i == 2) {
        top = "-"
        tname = "subtract"
    }
    if (i == 3) {
        top = "*"
        tname = "multiply"
    }
    if (i == 4) {
        top = "/"
        tname = "divide"
    }
    imarith ("ra.fits", top, "rb.fits", "real_"//tname//".fits", pixtype="real", calctype="real")
    imarith ("sa.fits", top, "sb.fits", "short_"//tname//".fits", pixtype="real", calctype="real")
    imarith ("ra.fits", top, 3.7, "number_"//tname//".fits", pixtype="real", calctype="real")
    imarith (3.7, top, "ra.fits", "reverse_"//tname//".fits", pixtype="real", calctype="real")
}
imstatistics ("ra.fits,rb.fits,sa.fits,sb.fits", fields="image,npix,mean,stddev,min,max", nclip=0, format=no, > "imstat.txt")
logout
