Progress and cancelling
=======================

.. currentmodule:: myraflib.protocol

``progress=True`` shows a bar in the terminal. A program can show the progress in its own way, with an object that has the
three methods of :class:`Progress`:

>>> from myraflib import Fits, FitsArray
>>> class Report:
...     def start(self, desc, sizes):
...         self.left = sum(sizes)
...         print(f"{desc}: {self.left} images")
...     def advance(self, segment):
...         self.left -= 1
...         print(f"{self.left} left")
...     def close(self):
...         print("over")
>>> images = FitsArray([Fits.sample(), Fits.sample()], progress=Report())
>>> table = images.imstat()
imstat: 2 images
1 left
0 left
over

.. autoclass:: Progress()
   :members:

.. autoclass:: CancelEvent()
   :members:
