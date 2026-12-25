myraf analyze
=============

.. command:: analyze

Examples
--------

When the results of a batch do not fit in memory, MYRaf keeps them in temporary files, in a folder called a session. They are
deleted when they are no longer needed. After a crash they are left over, and deleted by the next command, unless you tell
MYRaf to keep them:

.. code-block:: console

   $ myraf config set temp.auto_clean false
   false
   $ myraf analyze
   (no rows)

If there is a session in the list, save the images that were finished, and then delete it:

.. code-block:: bash

   myraf analyze --restore myraf-3fa91c07-4711-ab12cd34 --output-dir restored
   myraf analyze --delete myraf-3fa91c07-4711-ab12cd34

If several computers use the same folder for temporary files, for example on a network drive, the list has the sessions of
all of them. One of another computer can be restored, but not deleted, because it may still be in use there. It goes when
MYRaf starts on its own computer. If that computer no longer exists, or has a new name, delete the folder yourself.

Most commands write their images straight to files. It is mostly Python programs that leave a session behind. :doc:`/api/temp`
says more. In the window: :menuselection:`Tools --> Analyze storage`.
