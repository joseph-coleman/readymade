# readymade

**readymade** is a Python language version of a classic VB style coding experience. 
This is for small tools that might need a user interface.  You draw on a form,
double-click a button to write its code, press F5 to run.  **readymade** aims to
leave almost no time between having an idea and running the program.

> Still early: readymade is a pre-alpha. It works, and it's changing quickly.

![readymade's IDE, with a recipe book open in the designer](https://raw.githubusercontent.com/joseph-coleman/readymade/main/docs/images/ide.png)

## Install and start

readymade needs Python 3.11 or later, with Tkinter (Python's Windows and macOS
installers include it; on Linux it may be a separate package, like `python3-tk`).

```
python -m pip install "readymade[ide]"
readymade my-first-project
```

`readymade` opens the IDE, creating the project folder if it doesn't exist
(`python -m readymade.ide my-first-project` does the same). The `ide` extra adds syntax coloring
(Pygments), completion with Go to Definition (Jedi), and JPEG and other pictures in
the designer (Pillow). The IDE works without them. A program that uses Pillow, to
show those pictures or draw on them, needs it in its own project too
(Project > Add Library), so that Make EXE includes it.

Press F1 in the IDE for help on whatever you're working on.

## Your first program

A program that asks your name and says hello. Start with an empty project:

```
readymade hello
```

**1. Draw the form.** Double-click a control in the Toolbox to put it on the form, or click it
and drag out its place. You need two Labels, a TextBox and a Button. Click each one on the form
to select it, then change its `text` in the Properties panel:

| Control | `text` |
|---|---|
| Label1 | What's your name? |
| TextBox1 | *(empty)* |
| Button1 | Say hello |
| Label2 | *(empty)*: the greeting goes here, so make it wide |

![The form in the designer, with its button selected](https://raw.githubusercontent.com/joseph-coleman/readymade/main/docs/images/designer.png)

**2. Write the code.** Double-click the button. The code window opens with `Button1_click`
written for you: it runs when the button is clicked. Fill it in. Each control is there by name,
and the editor completes what you type:

![Writing Button1_click, with the completion list open](https://raw.githubusercontent.com/joseph-coleman/readymade/main/docs/images/code.png)

**3. Press F5.** Type a name and click the button.

![The program running: it says Hello, Ada!](https://raw.githubusercontent.com/joseph-coleman/readymade/main/docs/images/running.png)

That's the whole program. To give it to someone who doesn't have Python, use File > Make EXE.

### What's in the files

A form is two files, side by side. **Form1.py** is your code:

```python
from readymade import Form


class Form1(Form):
    def Button1_click(self):
        name = self.TextBox1.text.strip() or "World"
        self.Label2.text = f"Hello, {name}!"


if __name__ == "__main__":
    Form1.run()
```

**Form1.form** is the layout. The designer writes it, so you never have to, but it's plain JSON.
(It saves every property. These are the ones that matter here.)

```json
{
  "readymade_form": 1,
  "name": "Form1",
  "text": "Hello",
  "width": 320,
  "height": 128,
  "controls": [
    {"type": "Label", "name": "Label1", "text": "What's your name?", "left": 16, "top": 12, "width": 288, "height": 24},
    {"type": "TextBox", "name": "TextBox1", "text": "", "left": 16, "top": 40, "width": 184, "height": 28},
    {"type": "Button", "name": "Button1", "text": "Say hello", "left": 208, "top": 40, "width": 96, "height": 28},
    {"type": "Label", "name": "Label2", "text": "", "left": 16, "top": 84, "width": 288, "height": 24}
  ]
}
```

The IDE isn't needed to run it: with both files in a folder, `python Form1.py` does.

## What it does

- **A form designer.** Draw controls from the Toolbox (Label, TextBox, Button,
  CheckBox, OptionButton, ComboBox, ListBox, TreeView, ListView, DataTable, Calendar,
  DatePicker, TimePicker, ScrollBar, Slider, UpDown, ProgressBar, Frame, TabStrip, Grid,
  Image, Canvas, Timer), then set their properties in the Properties panel. Align and size them with the Format menu,
  design menus in the Menu Editor, and set the tab order by clicking. Control arrays work
  as in VB: `Digit[0]`, `Digit[1]`... share one `Digit_click(self, index)`. Anchors, docking
  (WinForms-style: a control fills an edge, or what's left) and Grids (rows and columns sized
  like WPF's: `auto, *, 2*, 120`) make forms that resize well. Buttons and Labels can show
  pictures, and flat buttons and button-look toggles make toolbars.
- **Double-click to code.** Double-clicking a control takes you to its event handler,
  written for you as a method named after it: `Button1_click`, `Form_load`. Code can add
  controls too (`self.add_control("Button", "Save", text="Save")`) and attach more handlers,
  as JavaScript does: `self.Save.on("click", self.save_all)`.
- **F5 to run.** While your program runs, the Immediate window runs Python inside it.
- **A debugger, as in VB.** A run-time error pauses the program on the line that failed,
  with its variables in Locals and the Call Stack. Set breakpoints (F9, with conditions,
  hit counts or log messages), step (F10, F11), set the next statement, and watch
  expressions, or break when one changes. `examples/debugging` walks through it all.
- **Any screen.** Forms are laid out in units of 1/96 inch, so one drawn at 100% looks the same,
  and sharp, at 150% or 200%.
- **Plain Python.** A form is two files: a `.form` file (JSON, for the layout) and a
  `.py` file (your code).  One can run the form directly with python without starting
  the IDE by running just the python file, `python path/to/Form.py`.
- **Projects.** A project has a `pyproject.toml`, its own virtual environment and
  libraries (Project > Add Library), linting and formatting with the tools you choose,
  and Make EXE (via PyInstaller), which turns it into a program that runs without Python.
- Light and dark: the IDE follows your computer's setting, and so can your programs (Project > Program Theme).
- **The toolkit is Tkinter**, which comes with Python, so programs need nothing else
  installed. Pillow, if you add it to a project, opens more picture formats and lets
  programs draw on pictures. An Image control can also show a matplotlib chart.
  A DataTable shows an SQLite database's table with no code (choose the file and the table in
  the Properties panel), and its rows go to a pandas DataFrame and back.

## Examples

The repository's `examples` folder has projects to open in the IDE (`readymade examples/controls`):

- **controls**: a recipe book using most of the controls for real jobs: docking, a toolbar of
  flat picture buttons and toggles, a control array, TabStrip, TreeView, ListView, UpDown,
  Slider, ScrollBar, ProgressBar and a Timer. Its README walks through each.
- **arrays**: controls made while the program runs: adding to a control array, `add_control()`,
  and handlers attached with `on()`.
- **datatable**: an order sheet in a DataTable: typed columns, as a database table has,
  edited like a spreadsheet; totals worked out with Column arithmetic, numpy-style slicing
  and conditions, CSV files, sorting.
- **sqlite**: an inventory in an SQLite database: a DataTable's columns made from a table's,
  the user's changes saved back (every row kept, the columns too), and what happens when
  someone else changed a row first.
- **viewer**: opens any SQLite database, lists its tables, and shows the one you choose.
- **sales**: a DataTable worked on with pandas: its rows as a DataFrame, some of them changed
  and put back, and a group-by shown in a second table.
- **dates**: a planner with a Calendar, DatePickers (one with a time, one that can be empty),
  a TimePicker, and a DataTable with date and time columns.
- **plot**: a matplotlib chart shown in an Image control, and drawn again as the controls
  change. It also shows how a library from PyPI gets into the project's own environment
  (.venv) and its pyproject.toml.
- **debugging**: a shopping basket with mistakes in it, and a walkthrough of the debugger.
- **anchors**: a form whose controls follow its size.
- **hello**: a small first program: type a name and click a button, laid out in a Grid.

## Disclosure

I used Claude.  Development is done on Linux, but I also test on Windows and Mac.

## License

MIT. See [LICENSE](LICENSE).
