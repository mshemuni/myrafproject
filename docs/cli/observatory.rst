myraf observatory
=================

.. command:: observatory

Examples
--------

.. code-block:: bash

   myraf observatory add "My garden" --lat 39.9 --lon 32.8 --height 1050
   myraf observatory list --own
   myraf hcalc timing "night*.fits" --location "My garden"

Astropy knows many observatories, so look at ``myraf observatory list`` first. The list is downloaded once. In the window:
:menuselection:`Tools --> Observatories`.
