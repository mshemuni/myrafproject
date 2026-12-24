myraf completion
================

.. command:: completion

With tab completion, the :kbd:`Tab` key finishes what you type: commands, options and their values, file names, the
keywords in the header of your file, settings and observatories.

bash
----

Add this line to ``~/.bashrc``:

.. code-block:: bash

   eval "$(myraf completion bash)"

zsh
---

Add this line to ``~/.zshrc``:

.. code-block:: bash

   eval "$(myraf completion zsh)"

It must stand below the line that turns on zsh's own completion, ``autoload -Uz compinit && compinit``. Add that one too if you
do not have it.

fish
----

Add this line to ``~/.config/fish/config.fish``:

.. code-block:: fish

   myraf completion fish | source

Try it
------

Open a new terminal, type ``myraf hs`` and press :kbd:`Tab`. If MYRaf is in a virtual environment, activate the environment
first: the line works only where the shell finds ``myraf``.
