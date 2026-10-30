"""A chart made with matplotlib, shown in an Image control, and drawn again as the controls
above it change. README.md walks through it."""

import numpy as np
from matplotlib.figure import Figure

from readymade import Form

SECONDS = 2  # how much of the curve shows
LINE = "#2a78d6"  # the curve's color
GRID = "#e1e0d9"  # light, so the grid stays behind the curve


class Form1(Form):
    def Form_load(self):
        self.Curve.list_index = 0  # (Sine: its change event draws the chart)

    def draw(self):
        """Make the chart the controls ask for, and show it."""
        name, frequency = self.Curve.text, self.Frequency.value
        self.FrequencyValue.text = f"{frequency} Hz"
        t = np.linspace(0, SECONDS, 1000)  # a thousand times, from 0 to 2 seconds

        figure = Figure( layout="constrained")  # (constrained: the labels fit, whatever its size)
        axes = figure.add_subplot()
        axes.plot(t, curve(name, frequency, t), color=LINE, linewidth=1.5)
        axes.set_title(f"{name}, {frequency} Hz", loc="left")
        axes.set_xlabel("Time (s)")
        axes.set_ylabel("Value")
        axes.set_xlim(0, SECONDS)
        axes.set_ylim(-1.15, 1.15)
        axes.spines[["top", "right"]].set_visible(False)
        if self.ShowGrid.value:
            axes.grid(color=GRID)

        self.Chart.picture = figure  # (sizing is stretch: drawn to fill the Image, at any size)

    # ----- the controls' events -----

    def Curve_change(self):
        self.draw()

    def Frequency_change(self):
        self.draw()

    def ShowGrid_click(self):
        self.draw()


def curve(name, frequency, t):
    """The named curve's values at times t (seconds): numpy works on all of them at once."""
    phase = frequency * t
    if name == "Cosine":
        return np.cos(2 * np.pi * phase)
    if name == "Damped sine":
        return np.exp(-1.5 * t) * np.sin(2 * np.pi * phase)
    if name == "Square wave":
        return np.where(phase % 1 < 0.5, 1.0, -1.0)
    if name == "Sawtooth":
        return 2 * (phase % 1) - 1
    return np.sin(2 * np.pi * phase)
