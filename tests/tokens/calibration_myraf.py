from myraflib import FitsArray

print(FitsArray.from_pattern("night/*.fits").reduce("reduced", masters="master"))
