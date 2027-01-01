from myraflib import FitsArray

curve = FitsArray.from_pattern("reduced/*.fits").light_curve(
    (75, 28), (80, 82), apertures=5, epadu="GAIN", target="20:20:00 +04:38:00", location=(36.82, 30.34, 2500))
curve.round(5)
curve.write("curve.csv")
print(curve["bjd", "dmag", "dmag_err"])
