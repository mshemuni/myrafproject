# Reference outputs

Outputs of independent software that the tests compare MYRaf with. The tools
were run once by hand; the tests only read the saved arrays.

## `iraf/`: geometry

IRAF 2.18.1 (Debian package `iraf` 2.18.1-2, amd64), tasks `images.imgeom`:
`imshift`, `rotate` and `blkavg`. The exact commands and parameters are in
`iraf/geometry.cl`; parameters not given there have IRAF's defaults.

- `input.npy` is the input: 83 x 67 pixels, float32, random values from 100 to
  1000. The size leaves partial blocks at both edges for `blkavg` 4 x 3.
- Every other array is the output of the command that names it.

To regenerate: write `input.npy` to `input.fits` (32-bit real), run
`irafcl -f geometry.cl` in that folder, and save each output as `.npy`.

Known differences from IRAF, so not saved here:

- `imshift` with `sinc` or `lsinc` gives wrong pixels in this IRAF.
  `t_imshift.x` passes the shift's fraction to `msisinit` in double precision,
  but `msisinit` takes a real, so the sinc table is made for another shift. On
  a smooth image the result was off by 7 to 38% of the signal's amplitude,
  or NaN. MYRaf uses the right fraction. `rotate` is not affected and its
  `sinc` and `lsinc` outputs are compared.
- IRAF reflects only once. If a shift, plus the interpolant's margin, reaches
  more than an image width outside, IRAF stops with "Pixel subscript out of
  bounds" or returns garbage; MYRaf keeps folding.
- `blkavg` on integer images works in integer arithmetic and truncates; `bin`
  returns float32 averages.
