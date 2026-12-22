set imtype = "fits"
set imclobber = yes
images
imgeom
imshift ("input.fits", "imshift_whole.fits", 5, -4, interp_type="linear", boundary_typ="reflect")
imshift ("input.fits", "imshift_linear.fits", 4.25, -3.5, interp_type="linear", boundary_typ="reflect")
imshift ("input.fits", "imshift_poly3.fits", 4.25, -3.5, interp_type="poly3", boundary_typ="reflect")
imshift ("input.fits", "imshift_poly5.fits", 4.25, -3.5, interp_type="poly5", boundary_typ="reflect")
imshift ("input.fits", "imshift_spline3.fits", 4.25, -3.5, interp_type="spline3", boundary_typ="reflect")
imshift ("input.fits", "imshift_drizzle.fits", 4.25, -3.5, interp_type="drizzle", boundary_typ="reflect")
rotate ("input.fits", "rotate_nearest.fits", 30., interpolant="nearest", boundary="reflect", verbose=no)
rotate ("input.fits", "rotate_linear.fits", 30., interpolant="linear", boundary="reflect", verbose=no)
rotate ("input.fits", "rotate_poly3.fits", 30., interpolant="poly3", boundary="reflect", verbose=no)
rotate ("input.fits", "rotate_poly5.fits", 30., interpolant="poly5", boundary="reflect", verbose=no)
rotate ("input.fits", "rotate_spline3.fits", 30., interpolant="spline3", boundary="reflect", verbose=no)
rotate ("input.fits", "rotate_sinc.fits", 30., interpolant="sinc", boundary="reflect", verbose=no)
rotate ("input.fits", "rotate_lsinc.fits", 30., interpolant="lsinc", boundary="reflect", verbose=no)
rotate ("input.fits", "rotate_drizzle.fits", 30., interpolant="drizzle", boundary="reflect", verbose=no)
blkavg ("input.fits", "blkavg_average.fits", 4, 3, option="average")
blkavg ("input.fits", "blkavg_sum.fits", 4, 3, option="sum")
logout
