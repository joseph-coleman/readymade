# Changes

What's new in each version of [readymade](https://github.com/joseph-coleman/readymade), newest
first. Each version's section here is also its notes on GitHub.

## 0.5.0 (unreleased)

- **The IDE follows your computer's light or dark setting**, with the new System theme in Tools >
  Options. It's the theme unless you've chosen one, so the IDE may turn dark with this version: choose
  Light there to keep it light. A change of the setting shows when you come back to the IDE. (On Linux
  it works where the desktop keeps the setting as GNOME does.)
- **Programs can be dark too**: Project > Program Theme makes a program dark, or light or dark as
  the computer it runs on is set when it starts. Colors you've chosen stay, with black or white text
  where you chose only the background. The designer shows your forms in the program's look, whatever
  the IDE's own theme. Programs look as they did unless you choose one. (On Windows a dark program's
  controls aren't drawn in Windows' own style, which can't be colored, and its menu bar stays white.)
- On a Mac set to dark, programs without a theme, which macOS makes dark, have readable text where
  you chose a light background, and a dark Calendar and table. They keep the look they start with.
  (Programs made with Make EXE need making again.)
- On Windows with the Dark theme, menu items that can't be used are plainly dimmed, without a white
  shadow behind their text.

## 0.4.0 (2026-12-31)

- **Sharp on high-DPI screens.** On Windows at 125%, 150% and up (and on Linux with Tk 9), the IDE
  and your programs are drawn at the screen's own resolution, not stretched and blurry. Forms keep
  their size and look: positions and sizes in `.form` files and in code are in units of 1/96 inch,
  whatever the screen, so forms you have need no change. Code that uses Tk directly
  (`self.Button1.widget`) works in the screen's pixels. A picture can have a sharper version beside
  it, `logo@2x.png` for `logo.png`. To turn it off, set the environment variable `READYMADE_SCALE`
  to 1.
- The form designer scrolls when a form is bigger than the space for it: with its scrollbars, or
  the mouse wheel (Shift for sideways).
- With Tk 9 (which newer Pythons come with), the Properties panel is no longer empty, and forms
  with a Calendar load. Keys typed with Shift have the same names in `keydown` as in `keyup`, and
  typing a `.` in code offers completions.
- On a Mac, the Columns dialog opens over the IDE, not where it last was.
- On a Mac with Tk 9.1, forms with a ComboBox load (its list is the system's own menu there), and a
  DataTable's first row can be chosen.
- The Properties panel and the Toolbox scroll with the mouse anywhere in them, not only over their
  boxes and buttons, and a tooltip no longer gets in the way.
- On a Mac with Tk 9, two fingers on the trackpad scroll the designer (sideways too), the Toolbox
  and the Properties panel. Tk 9 also draws a font you've given a size a third bigger on a Mac than
  Tk 8 did, as big as it is on Windows beside the rest of the form.
- Choosing a picture from outside the project also brings its high-resolution one (`logo@2x.png`
  beside `logo.png`).

## 0.3.0 (2026-12-30)

### DataTables and SQLite

- **Choose a database in the designer.** Set a DataTable's `dbfile` and `dbtable` in the
  Properties panel: its columns are made from the table's, and its rows load when the program
  runs, with no code. **From Database** in the Columns dialog adds columns the table has gained.
- `dbmode` says how the database is used: `editable`, `readonly`, or `columns` (no rows). Make EXE
  includes the database to suit, and an editable one is copied to each user's data folder.
- `load_sql()` and `save_sql()` take `dbfile=` and `dbtable=`, and `load_sql()` takes `query=`. The
  names they had before (`db`, `source`, `table`) still work.
- `user_path()` says where a program can write its files, once it's made with Make EXE.
  `sql_tables()` lists a database's tables.

### More for DataTables

- **pandas:** `to_pandas()`, `from_pandas()` and `update_pandas()` take a DataTable's rows to a
  DataFrame and back.
- **Number formats:** `{:,}`, `{:.1%}`, `${:,.2f}` and the like, for number and money columns.
- Resting the mouse on a row that breaks a rule says what's wrong with it.
- Much faster with many rows, in loading, sorting, and formulas that use only their own row.

### The IDE

- **Help beside the completion list:** what the chosen name is, and its arguments. Ctrl+Space
  inside a call offers that call's arguments first.
- **Back and Forward** after Go to Definition, or a jump from the Find, Problems or Breakpoints
  tab: Alt+Left and Alt+Right, or ⌘[ and ⌘] on a Mac.
- Code tabs close with their ×, a middle click, or a right click (Close Others too).
- Choosing a project's Python offers the environments and Pythons found, not just any file.
- An error inside a library pauses on your line that called it, not in the library's code.
- The IDE has an icon of its own, sharp on high-DPI screens.
- **Program icons** are easier to set: the Icon row in the Project tree, or in Make EXE's dialog.
  A program without one has a plain readymade icon, the same when it's run and once it's made.

### Also

- An Image control shows a matplotlib chart: `self.Image1.picture = figure`.
- New examples: **plot** (matplotlib), **sales** (pandas) and **viewer** (any SQLite database).
- Fixed: closing a form just as a tooltip was about to show could break another form's timers.

## 0.2.0 (2026-10-17)

- **DataTable:** a table of typed columns, edited like a spreadsheet, with sorting, filtering,
  formulas, rules, undo and CSV files. Code reaches its data with slices and conditions, much as
  numpy does. Its columns are set in the designer's Columns dialog.
- **SQLite:** `load_sql()` and `save_sql()` load a database table and save the changes back.
- **Calendar**, **DatePicker** and **TimePicker** controls.
- `add_control()` and `on()`: make controls, and attach event handlers, while a program runs.
- Docked controls can have a splitter to resize them, and forms a smallest and largest size.

## 0.1.0 (2026-10-12)

- **A debugger:** breakpoints (with conditions, or log messages), stepping, Locals, watches and
  the call stack. An error pauses the program on the line that failed.
- **New controls:** TreeView, ListView, TabStrip, Grid, Slider, ScrollBar, UpDown and ProgressBar.
- **Layout:** anchors, docking and Grids, for forms that resize well.
- **Control arrays**, access keys, form keyboard events, and pictures on buttons and labels.
- Linting (the Problems tab), a dark theme, and icons in the Toolbox.
- Make EXE has a dialog for the program's name, version and details, and programs can have an icon.
- Many fixes for macOS.

## 0.0.1 (2026-10-06)

- The first version: a form designer, a code window, and F5 to run.
