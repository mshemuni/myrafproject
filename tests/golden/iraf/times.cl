# IRAF 2.18.1 "setjd" and "setairmass" outputs for the reference set. Run by make.py in a folder that has
# t1.fits, t2.fits, ... (one pixel; DATE-OBS, UT, EXPTIME, RA, DEC, EPOCH), their list t.lis, and st.cmd, which
# gives asthedit the sidereal time. IRAF counts the longitude to the west.
noao
observatory.observatory = "obspars"
observatory.name = "Bakirlitepe"
observatory.longitude = -30.3355542
observatory.latitude = 36.8213889
observatory.altitude = 2496.
observatory.timezone = 0.
astutil
asthedit ("@t.lis", "st.cmd", table="", update=yes, verbose=no)
setjd ("@t.lis", observatory="obspars", date="date-obs", time="", exposure="exptime", ra="ra", dec="dec", epoch="epoch", jd="jd", hjd="hjd", ljd="", utdate=yes, uttime=yes, listonly=no)
setairmass ("@t.lis", observatory="obspars", intype="beginning", outtype="effective", airmass="aireff", utmiddle="utmid", show=no, update=yes, override=yes)
setairmass ("@t.lis", observatory="obspars", intype="beginning", outtype="beginning", airmass="airbeg", utmiddle="utmid", show=no, update=yes, override=yes)
setairmass ("@t.lis", observatory="obspars", intype="beginning", outtype="middle", airmass="airmid", utmiddle="utmid", show=no, update=yes, override=yes)
setairmass ("@t.lis", observatory="obspars", intype="beginning", outtype="end", airmass="airend", utmiddle="utmid", show=no, update=yes, override=yes)
logout
