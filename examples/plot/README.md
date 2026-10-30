# A chart with matplotlib

A chart made with [matplotlib](https://matplotlib.org), shown in an Image control, and drawn
again as you change the controls above it. matplotlib isn't part of Python, so this project
also shows how a program gets a library from PyPI. The library is installed in the project's
own environment, and the project keeps a list of the libraries it needs.

## The project's environment

matplotlib is listed in the project's **pyproject.toml**:

```toml
[project]
dependencies = ["matplotlib"]
```

That's the list the Project Explorer shows under **Libraries**. Open the project in the IDE:

    readymade examples/plot

choose **Project > Create Environment...**, then pick a Python. The IDE makes a **.venv**
folder in the project (Python's own `venv`) and pip-installs everything in the list into it.
matplotlib brings numpy with it. The Immediate window shows pip's progress. From then on, the
program runs with the .venv's Python (the Project Explorer's Python row says which), so it
can `import matplotlib`. Press **F5**.

**In a project of your own**, use **Project > Add Library...** (or double-click Libraries in
the Project Explorer) and type `matplotlib`. The IDE pip-installs it into the project's
environment and adds it to pyproject.toml, offering to make the environment first if there
isn't one yet.

The .venv stays on this machine (git ignores it), since it's made for this computer's
Python. Someone else who opens the project makes their own, and gets the same libraries
from the same list. **File > Make EXE** also builds from the .venv, so the program it makes
includes matplotlib.

## The chart

**Try:** pick a curve, slide the frequency, and turn the grid lines off. Make the form bigger
and the chart grows with it.

**How:** the form has an Image, **Chart**, docked to fill the space below the controls, with
sizing **stretch**. `draw()` makes a matplotlib Figure and shows it there:

```python
from matplotlib.figure import Figure

def draw(self):
    figure = Figure(layout="constrained")
    axes = figure.add_subplot()
    axes.plot(t, values)
    axes.set_xlabel("Time (s)")
    self.Chart.picture = figure
```

- An Image's `picture` is usually a file, but code can set it to a Figure too. With sizing
  `stretch` (or `zoom`, which keeps the Figure's shape), the Figure is drawn at the Image's
  size rather than scaled, so it stays sharp. When the Image is resized, the chart it had is
  scaled until the resizing stops, then drawn again at the new size.
- The chart is drawn when `picture` is set, so to show a change, set it again. Here each
  change makes a new Figure, which is the simplest way. `Curve_change`, `Frequency_change`
  and `ShowGrid_click` each call `draw()`.
- It's a `Figure`, not `matplotlib.pyplot`. pyplot is for charts in windows of its own. A
  Figure only draws where it's put.
- `layout="constrained"` works the margins out again whenever the chart changes size, so the
  labels always fit.

The numbers come from numpy: `np.linspace(0, 2, 1000)` makes a thousand times, and
`np.sin(2 * np.pi * frequency * t)` works out the values at all of them at once (`curve()` at
the bottom of Form1).
