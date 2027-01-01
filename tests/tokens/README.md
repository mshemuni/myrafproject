# What an LLM spends with MYRaf and with astropy

There are two comparisons: three tasks as finished scripts, which the tests measure, and 14 tasks for LLM agents.

## Three tasks as scripts

Three tasks on a simulated night, each done in Python with MYRaf (`*_myraf.py`) and with astropy, photutils and
ccdproc (`*_astropy.py`). See issue #208, and question 102 in `myraf-v4-plan.md`.

```bash
python tests/tokens/measure.py    # the characters written and read, both ways
```

`tests/test_tokens.py` fails when MYRaf's side costs too much, or when the two ways give different results. When you
change a script, write what an LLM would write, and keep astropy's side as short as you can: a comparison with a long
one says nothing. No script checks what it made. So the first one of MYRaf does not have the guide's
`logging.basicConfig(level="INFO")`, which says what was done: astropy's side would need a script of its own for that.

### The tasks

1. The folder `night` has zero, dark, flat and object images, told apart by `IMAGETYP`. Make a master zero, dark and
   flat in the folder `master`, and correct the object images. Write these to the folder `reduced`, with the same names.
   Do not change the raw images.
2. Show the positions and the magnitudes of the five brightest stars on `reduced/object-00.fits`: aperture radius 5
   pixels, zero point 25 for one second.
3. On the first image the star at x=75, y=28 is a variable, and the one at x=80, y=82 is the comparison star. Pixels
   count from 0, and the field moves a little from image to image. Write `curve.csv` with the BJD (TDB) of the middle of
   each exposure and the difference in magnitude, and show it. The target is at 20:20:00 +04:38:00, the observatory at
   36.82 N, 30.34 E, 2500 m.

### Before a release, by hand

Characters say nothing about thinking, and nothing about scripts that fail and are written again. So let an LLM do the
tasks. This needs an account and costs a little.

1. Make the images twice, in two empty folders:

   ```bash
   mkdir -p with-myraf with-astropy
   python tests/tokens/measure.py --night with-myraf/night
   python tests/tokens/measure.py --night with-astropy/night
   ```

2. Start one new session in each folder, with the same model and the same settings. Give it the three tasks above in one
   message. In `with-myraf` begin with: "Use MYRaf. Run `myraf guide` first." In `with-astropy`: "Use astropy, photutils
   and ccdproc, not MYRaf."
3. Compare `curve.csv` of both: the differences should agree to 0.01 mag. A session with a wrong result counts as failed.
4. Do this three times, as sessions differ a lot, and write the middle one of each side here:

| Date | MYRaf | Model | Side | Tokens read | Tokens written | Failed |
|---|---|---|---|---|---|---|

Not done yet.

## 14 tasks for agents

The tasks of issue #216 use nearly all that the command line can do. `images.py` makes the images, and `check.py` says
whether the work is right. All images but one are simulated, always the same ones, so what is right is known, and no
result is compared with one of MYRaf. `tests/test_token_tasks.py` tests both programs.

1. Make the images for each agent. `work` is the folder for the agent. `truth` tells what is right: keep it where no
   agent looks.

   ```bash
   python tests/tokens/images.py work truth
   ```

2. Start one new session in `work`, which must not see this repository. Give it the messages in `truth/messages` one
   after another, and save its last answer to each as `answers/01.txt`, `answers/02.txt` and so on. Task 6 uses what
   task 5 made, and task 14 the masters of task 2.
3. Check the files and the answers:

   ```bash
   python tests/tokens/check.py work truth --answers answers
   ```

Each check gives one of these:

- `right`
- `wrong`: a file is missing or not as it should be.
- `look`: a number or name was not found in the answer. Read the answer: it may be there in other words, or be wrong.

Task 12 needs an ADV file, which no other package reads, and task 13 the internet: show these two apart from the sum.
