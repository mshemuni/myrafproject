myraf config
============

.. command:: config

Examples
--------

.. code-block:: console

   $ myraf config get workers
   0
   $ myraf config set workers 4
   4
   $ myraf config reset workers

:doc:`/api/config` explains the settings that matter most, and ``myraf config show`` lists all of them. You can show that
list to others: of your API key it only says that it is set. ``myraf config get api_key`` prints the key.

The window uses the same settings, and changes them in :menuselection:`Tools --> Settings`.
