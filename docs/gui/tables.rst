Result tables
=============

Everything that is measured or listed opens as a table in a window of its own. It is not saved until you export it.

Sorting and filtering
---------------------

A click on the title of a column sorts by it, a second one the other way round, and a third puts the rows back in their own
order.

Write in the field at the top to see only some of the rows:

- Words: ``m51 fits`` shows the rows that have both words, in any column.
- Conditions: ``mag < 12``, ``id = 3``, ``datetime > 2026-01-01``. The signs are ``=``, ``!=``, ``<``, ``<=``, ``>`` and
  ``>=``. The name is that of a column, without its unit.
- Several of them together: ``mag < 12 id != 3``.

A number is shown with 12 digits, and a file by its name only. Keep the mouse on a cell to see all of it.

Copy, export and plot
---------------------

These work on the rows you see, in the order you see them.

- :guilabel:`Copy` (:kbd:`Ctrl+C`) copies the selected cells with the titles of their columns, ready for a spreadsheet. If
  none is selected, it copies the whole table.
- :guilabel:`Export…` (:kbd:`Ctrl+S`) writes a file. ECSV keeps units, times and sky positions, and astropy reads it back as
  it was. CSV is for spreadsheets. FITS and VOTable are for other programs, such as TOPCAT.
- :guilabel:`Plot…` (:kbd:`Ctrl+P`) draws one column over another. Choose the columns in *X* and *Y*, and *Points*, *Line*
  or *Histogram*. *Invert Y* puts small numbers at the top; for magnitudes it is on from the start. The buttons under it
  zoom, move and save the picture.

.. _marks:

Marks on the images
-------------------

A table with positions has three more buttons:

- :guilabel:`Marks` marks the rows you see on the images. Those you select are orange. With a filter, only some stars are
  marked.
- :guilabel:`Show` (:kbd:`Ctrl+I`), or a double-click on a row, goes to that position on its image.
- :guilabel:`Use in Photometry` puts the rows you see into the list of the :ref:`Photometry <tool-photometry>` form. If the
  table is about several images, it takes those of the image you looked at last.

If you change an image after it was measured, the line at the bottom says so: the positions may no longer fit.
