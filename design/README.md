# The paper town

The pictures on the website are made with [Blender](https://www.blender.org/) 5.2 and Python scripts. There
is no model file: the scripts build the town each time.

| File | What it does |
|---|---|
| `town.py` | Builds the town and renders one view, in white or in colour, or a mask of the three projects |
| `steps.py` | The "How it works" scenes, and an earlier robot that the page no longer uses |
| `town_encode.py`, `steps_encode.py` | Turn the renders into the pictures the page uses (need Pillow and NumPy) |
| `coloured_closeups/` | The project pictures in colour, ready for when a project's record has been checked |

    blender -b --factory-startup -P town.py -- color wide wide_color.png 100 144
    blender -b --factory-startup -P steps.py -- color step1 step1_color.png 100 128

The arguments are: colour mode (`white`, `color` or `mask`), view (`wide`, `tall`, `whistle`, `cams` or `dome`),
output file, size in percent, samples. The scripts ask for an NVIDIA graphics card (OptiX); without one,
change the device settings near the end of `town.py`. `town_encode.py` also prints the positions of the
project cut-outs, which go into `server/site/static/site.css`.

The AI Circle robot (`robot-*.webp` on the page) comes from a separate Blender model that is not in this
repository yet.

It is an illustration, not a map: places keep their real order and direction, and distances are squeezed.
In the project pictures white means "record not checked yet". Blue tracing paper marks what isn't standing,
and the train horns that the whistle project is about.
