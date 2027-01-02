"""The form design surface: draw, select, move and resize controls on a grid.

Controls in the designer are the same Control classes the runtime uses, created
in design mode, so what you see while designing is what you get when running.
A control drawn inside a Frame belongs to that Frame, and its position is
relative to it.

The design, and so the grid and what's snapped to it, is in units (see readymade.scaling);
where the mouse is, and everything placed on the canvas here, is in the screen's pixels.

The form editor owns the selection (app.selection, the reference control last).
Ctrl+click adds or removes a control; dragging a box on the form selects the
controls it touches. Selected controls always share a container.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from readymade import darktheme, menus, scaling, wheel
from readymade.controls import (GRID_CELL, create, grid_of, inner_for, page_at, repaint_inside, show_as_default,
                                show_page, shown_page)
from readymade.form import FORM
from readymade.ide import options, tooltips
from readymade.ide.formlook import FORM_CLASS

GRID = 8
HANDLE = 6
SURROUND = "#808080"
MARGIN = 16  # of the workspace, around the form
WHEEL = 48  # how far a notch of the mouse wheel scrolls
_CONTROL_KEY = menus.primary_mask()  # Ctrl (⌘ on a Mac) in a Tk event's state, for Ctrl+click

# Selection handles: (x fraction, y fraction) of the control -> cursor.
_HANDLES = {
    (0, 0): "top_left_corner",
    (0.5, 0): "top_side",
    (1, 0): "top_right_corner",
    (0, 0.5): "left_side",
    (1, 0.5): "right_side",
    (0, 1): "bottom_left_corner",
    (0.5, 1): "bottom_side",
    (1, 1): "bottom_right_corner",
}


def snap(value):
    return round(value / GRID) * GRID


class DesignSurface(tk.Frame):
    def __init__(self, master, app):
        super().__init__(master, bg=SURROUND)
        chrome = options.theme().chrome
        self.app = app
        self.controls = {}
        self._markers = []  # the corner marks of a multiple selection
        self._drag = None  # (kind, control, x_root, y_root, {name: original geometry})
        self._grid_drag = None  # [kind, control, grid, target cell] while dragging in a Grid
        self._band = None  # (container, x, y) while drawing a new control
        # While dragging a box to select controls: (screen x, y, adding, the Frame it's in or None,
        # the Frame Ctrl+clicked, toggled if the mouse doesn't move).
        self._lasso = None
        self._form_drag = (0, 0, 0, 0)  # (x_root, y_root, width, height) while resizing the form
        self.tab_order_next = None  # in Format > Tab Order: the number the next click gives
        self._badges = []

        self.window = tk.Frame(self, class_=FORM_CLASS, relief=tk.RAISED, bd=scaling.px(2))
        self._margin, self._handle = scaling.px(MARGIN), scaling.px(HANDLE)  # (in pixels)
        # A form bigger than the workspace scrolls: the window is placed further up or left.
        self._offset = [0, 0]  # how far it's scrolled, across and down
        self._resizing_form = False
        self.bars = [ttk.Scrollbar(self, orient=way, command=lambda *args, i=i: self._bar_moved(i, *args))
                     for i, way in enumerate((tk.HORIZONTAL, tk.VERTICAL))]
        self.corner = ttk.Frame(self)  # where the two bars meet, over the form
        self.window.place(x=self._margin, y=self._margin)
        for widget in (self, self.window):
            widget.bind("<Configure>", lambda e: self._fit_scrolling(), add="+")
        self._wheel_tag = f"DesignWheel{id(self)}"
        wheel.on_scroll(lambda sequence, function: self.bind_class(self._wheel_tag, sequence, function), self._wheeled, WHEEL)
        self.title = tk.Label(self.window, anchor="w", bg="#000080", fg="white", padx=scaling.px(4))
        self.title.pack(fill=tk.X)
        # The form's menu bar, shown when it has one. Clicking an item opens its click handler, as in VB.
        self.menubar = tk.Frame(self.window)
        self.canvas = tk.Canvas(self.window, highlightthickness=0, bd=0, bg=self.window.cget("bg"))
        self.canvas.pack()
        self.canvas.bind("<ButtonPress-1>", self._canvas_press)
        self.canvas.bind("<B1-Motion>", self._motion)
        self.canvas.bind("<ButtonRelease-1>", self._release)
        self.canvas.bind("<Double-Button-1>", lambda e: app.goto_handler(FORM, "load"))
        self.canvas.bind("<Delete>", lambda e: self.app.delete_selection())
        self.canvas.bind("<Escape>", lambda e: self.stop_tab_order())
        # Arrows move the selected controls a grid step (Ctrl: 1 pixel); with Shift they resize them.
        for key, dx, dy in (("Left", -1, 0), ("Right", 1, 0), ("Up", 0, -1), ("Down", 0, 1)):
            ctrl = menus.tk_modifier("Ctrl") + "-"  # ⌘ on a Mac, where Control+arrows switch desktops
            for modifiers, step, resize in (("", GRID, False), (ctrl, 1, False), ("Shift-", GRID, True), (ctrl + "Shift-", 1, True)):
                self.canvas.bind(f"<{modifiers}{key}>", lambda e, x=dx * step, y=dy * step, r=resize: self._arrow(x, y, r))

        if menus.tk_modifier("Alt") == "Alt":  # Alt+Left and Alt+Right are Back and Forward (menubar.py), not an arrow
            for key in ("Left", "Right"):
                self.canvas.bind(f"<Alt-{key}>", lambda e: None)

        self.form_handle = tk.Frame(self, bg="black", width=self._handle, height=self._handle, cursor="bottom_right_corner")
        self.form_handle.place(in_=self.window, relx=1.0, rely=1.0)
        self.form_handle.bind("<ButtonPress-1>", self._form_handle_press)
        self.form_handle.bind("<B1-Motion>", self._form_handle_motion)
        self.form_handle.bind("<ButtonRelease-1>", self._form_handle_release)

        self.handles = {}
        for spot, cursor in _HANDLES.items():
            handle = tk.Frame(self.canvas, bg="black", width=self._handle, height=self._handle, cursor=cursor)
            handle.bind("<ButtonPress-1>", lambda e, s=spot: self._start_drag(e, s))
            handle.bind("<B1-Motion>", self._motion)
            handle.bind("<ButtonRelease-1>", self._release)
            self.handles[spot] = handle
        # The rubber band shown while drawing: four thin lines that stay above other controls.
        self.band = [tk.Frame(self.canvas, bg="black") for _ in range(4)]
        self._wheels(self)
        self.apply_chrome(chrome)
        self._color_form()

    # ----- scrolling -----

    def _view(self):
        """(the size of what there is to see, the room to see it in, whether each bar shows),
        each across and down."""
        whole = [self.window.winfo_reqwidth() + 2 * self._margin, self.window.winfo_reqheight() + 2 * self._margin]
        room = [self.winfo_width(), self.winfo_height()]
        shown = [whole[0] > room[0], whole[1] > room[1]]
        thick = [self.bars[0].winfo_reqheight(), self.bars[1].winfo_reqwidth()]
        for i in (0, 1):  # (a bar takes room, which may call for the other)
            if shown[1 - i] and whole[i] > room[i] - thick[1 - i]:
                shown[i] = True
        return whole, [room[i] - (thick[1 - i] if shown[1 - i] else 0) for i in (0, 1)], shown

    def _fit_scrolling(self):
        """Show the scrollbars the form needs, and keep it from being scrolled past its end."""
        if self.winfo_width() <= 1:  # (not on the screen yet)
            return
        whole, room, shown = self._view()
        for i, bar in enumerate(self.bars):
            if not self._resizing_form:  # (or it would move from under the mouse)
                self._offset[i] = max(0, min(self._offset[i], whole[i] - room[i]))
            if not shown[i]:
                bar.place_forget()
                continue
            bar.set(self._offset[i] / whole[i], min(1, (self._offset[i] + room[i]) / whole[i]))
            if i == 0:
                bar.place(x=0, rely=1, anchor="sw", width=room[0])
            else:
                bar.place(relx=1, y=0, anchor="ne", height=room[1])
            bar.lift()
        if all(shown):
            self.corner.place(relx=1, rely=1, anchor="se", width=self.bars[1].winfo_reqwidth(),
                              height=self.bars[0].winfo_reqheight())
            self.corner.lift()
        else:
            self.corner.place_forget()
        self.window.place(x=self._margin - self._offset[0], y=self._margin - self._offset[1])

    def scroll(self, across=0, down=0):
        """Scroll by so many pixels. True if there was anywhere to go."""
        before = list(self._offset)
        self._offset = [self._offset[0] + round(across), self._offset[1] + round(down)]
        self._fit_scrolling()
        return self._offset != before

    def _bar_moved(self, i, action, amount, unit=None):
        """A scrollbar's command: across (0) or down (1)."""
        whole, room, _ = self._view()
        if action == "moveto":
            step = float(amount) * whole[i] - self._offset[i]
        else:
            step = int(amount) * (room[i] * 0.9 if unit == "pages" else scaling.px(WHEEL))
        self.scroll(*((step, 0) if i == 0 else (0, step)))

    def _wheels(self, widget):
        """The mouse wheel over a widget (and those in it) scrolls the form, not the control."""
        if self._wheel_tag not in widget.bindtags():
            widget.bindtags((self._wheel_tag, *widget.bindtags()))
        for child in widget.winfo_children():
            self._wheels(child)

    def _wheeled(self, across, down):
        if not self._drag and not self._grid_drag and not self._band and not self._lasso and not self._resizing_form:
            self.scroll(across, down)

    def see(self, name):
        """Scroll a control into sight, if it isn't all there."""
        control = self.controls.get(name)
        if control is None or not self.winfo_viewable():
            return
        self.update_idletasks()
        if not control.widget.winfo_viewable():
            return
        room, steps = self._view()[1], []
        for start, size, view in ((control.widget.winfo_rootx() - self.winfo_rootx(), control.widget.winfo_width(), room[0]),
                                  (control.widget.winfo_rooty() - self.winfo_rooty(), control.widget.winfo_height(), room[1])):
            past = start + size + self._margin - view
            steps.append(start - self._margin if start < 0 or size + 2 * self._margin > view and past > 0 else max(past, 0))
        self.scroll(*steps)

    # ----- building from the design -----

    def apply_chrome(self, chrome):
        """The workspace around the form (the form itself keeps its own colors: it shows the program)."""
        self.configure(bg=chrome.workspace if chrome else SURROUND)
        self.form_handle.configure(bg="white" if chrome else "black")  # (it's on the workspace, not the form)

    def apply_look(self):
        """The program's look has changed (see formlook): the form is drawn again in it."""
        self._color_form()
        self.rebuild()

    def _color_form(self):
        """The form's usual background, and marks that show on it."""
        dark = darktheme.designed
        back = dark.window if dark else self.window.configure("background")[3]  # (Tk's own)
        for widget in (self.window, self.menubar, self.canvas):
            widget.configure(background=back)
        self._mark, self._hollow = ("white", "black") if dark else ("black", "white")
        for widget in (*self.handles.values(), *self.band):
            widget.configure(background=self._mark)

    def rebuild(self):
        shown = {name: shown_page(c) for name, c in self.controls.items() if c.has_pages}
        for control in self.controls.values():
            control.widget.destroy()
        self.controls = {}
        self.refresh_form()
        self.refresh_menu()
        for spec in self.app.design.controls:
            self.add(spec)
        for name, page in shown.items():  # (the pages being worked on, not each TabStrip's starting tab)
            if name in self.controls:
                show_page(self.controls[name], page)
        self.show_selection()
        self.show_tab_order()

    def refresh_form(self):
        design = self.app.design
        self.title.configure(text=design.text)
        self.canvas.configure(width=scaling.px(design.width), height=scaling.px(design.height),
                              background=design.backcolor or self.window.cget("background"))
        repaint_inside(self.canvas)  # controls showing the form's color
        for control in self.controls.values():
            self._mark_default(control)
        self._draw_grid(design.width, design.height)

    def _mark_default(self, control):
        """The form's default button shows a heavier border, as it will when the program runs."""
        if control.can_be_default:
            show_as_default(control, control.name == self.app.design.default_button)

    def refresh_menu(self):
        for child in self.menubar.winfo_children():
            child.destroy()
        items = [i for i in self.app.design.menu if i.get("text") != menus.SEPARATOR]
        if not items:
            self.menubar.pack_forget()
            return
        self.menubar.pack(fill=tk.X, before=self.canvas)
        for item in items:
            label, underline = menus.parse_text(item.get("text", ""))
            button = tk.Menubutton(self.menubar, text=label, underline=underline, padx=scaling.px(6), takefocus=0)
            button.pack(side=tk.LEFT)
            if item.get("items"):
                dropdown = tk.Menu(button, tearoff=False)
                menus.build(dropdown, item["items"], self._menu_entry)
                button["menu"] = dropdown
            else:
                button.bind("<ButtonRelease-1>", lambda e, n=item["name"]: self.app.goto_handler(n, "click"))
        self._wheels(self.menubar)

    def _menu_entry(self, item, menu, index, variable):
        if variable is None:
            return None  # a submenu

        def command():
            variable.set(bool(item.get("checked", False)))  # show the designed state, not a toggle
            self.app.goto_handler(item["name"], "click")

        return command

    def add(self, spec):
        container = self.controls.get(spec.get("container"))
        control = create(self.canvas if container is None else inner_for(container, spec), spec, design=True,
                         folder=self.app.path.parent)  # the project's folder, for pictures
        for widget in control.design_widgets():
            widget.bind("<ButtonPress-1>", lambda e, c=control: self._control_press(e, c))
            widget.bind("<B1-Motion>", self._motion)
            widget.bind("<ButtonRelease-1>", self._release)
            widget.bind("<Double-Button-1>", lambda e, c=control: self._control_double(c))
        self._wheels(control.widget)
        self.controls[control.name] = control
        _follow_size(spec, control)
        self._mark_default(control)
        if container is not None and container.arranges_inside:
            container.arrange()  # into its cell
        self._lift_handles()

    def refresh_control(self, name):
        control = self.controls[name]
        spec = self.app.design.control(name)
        defaults = control.prop_defaults()
        if control.has_pages and len(spec.get("tabs", defaults["tabs"])) != len(control.tabs):
            self.rebuild()  # (pages come and go: what's on them is made again, on its page)
            return
        if any(spec.get(prop, defaults[prop]) != getattr(control, prop) for prop in control.recreate_props):
            self._recreate(spec)
        else:
            for prop, default in defaults.items():
                setattr(control, prop, spec.get(prop, default))
            if grid_of(control) is not None:
                for prop, default in GRID_CELL.items():
                    setattr(control, prop, spec.get(prop, default))
            _follow_size(spec, control)
        self.show_selection()

    def _recreate(self, spec):
        """Rebuild a control whose widget type depends on a property (not for containers)."""
        self.controls.pop(spec["name"]).widget.destroy()
        self.add(spec)
        # add() puts it on top; put it back below the siblings that came after it.
        specs = self.app.design.controls
        for later in specs[specs.index(spec) + 1 :]:
            if later.get("container") == spec.get("container"):
                self.controls[spec["name"]].widget.lower(self.controls[later["name"]].widget)
                break

    def rename(self, old, new):
        control = self.controls.pop(old)
        control.name = new
        self.controls[new] = control

    def remove(self, name):
        control = self.controls.pop(name)
        grid = grid_of(control)
        control.widget.destroy()
        if grid is not None and grid.name in self.controls:
            grid.arrange()  # the rest of the Grid may change size
        self.show_selection()

    def show_selection(self):
        """One selected control gets resize handles; several get corner marks, solid on the
        reference control (the last one selected) and hollow on the others."""
        for marker in self._markers:
            marker.destroy()
        self._markers = []
        selection = [self.controls[n] for n in self.app.selection if n in self.controls]
        if len(selection) != 1:
            for handle in self.handles.values():
                handle.place_forget()
        if not selection:
            return
        for control in selection:  # (on a page that isn't showing: show it)
            spec = self.app.design.control(control.name)
            container = self.controls.get(spec.get("container")) if spec else None
            if container is not None and container.has_pages and inner_for(container, spec) is not container.inner:
                show_page(container, spec.get("page", 0))
        self.canvas.update_idletasks()
        if len(selection) == 1:
            for spot, handle in self.handles.items():
                self._place_at(handle, selection[0], spot)
            self._lift_handles()
            return
        for control in selection:
            reference = control is selection[-1]
            for spot in ((0, 0), (1, 0), (0, 1), (1, 1)):
                marker = tk.Frame(self.canvas, width=self._handle, height=self._handle, highlightthickness=1,
                                  bg=self._mark if reference else self._hollow, highlightbackground=self._mark)
                self._place_at(marker, control, spot)
                marker.bind("<ButtonPress-1>", lambda e, c=control: self._control_press(e, c))
                marker.bind("<B1-Motion>", self._motion)
                marker.bind("<ButtonRelease-1>", self._release)
                self._markers.append(marker)

    def _place_at(self, handle, control, spot):
        """Put a handle or marker on a control's edge: spot is how far across and down, 0 to 1."""
        x, y = self._on_canvas(control)
        width, height = scaling.bare(control._rect())
        handle.place(x=int(x + spot[0] * width - self._handle / 2), y=int(y + spot[1] * height - self._handle / 2))

    def _on_canvas(self, control):
        """Where a control is on the canvas, measured on screen, since a control inside a
        Frame is positioned relative to the Frame."""
        return (control.widget.winfo_rootx() - self.canvas.winfo_rootx(),
                control.widget.winfo_rooty() - self.canvas.winfo_rooty())

    def _lift_handles(self):
        for handle in self.handles.values():
            handle.lift()

    def _draw_grid(self, width, height):
        self.canvas.delete("grid")
        dot = scaling.line(1)
        for x in range(GRID, width, GRID):
            for y in range(GRID, height, GRID):
                left, top = scaling.px(x), scaling.px(y)
                self.canvas.create_line(left, top, left + dot, top, fill="#606060", width=dot, tags="grid")

    # ----- mouse handling -----

    # ----- Format > Tab Order: click the controls in the order Tab should take -----

    def start_tab_order(self):
        self.tab_order_next = 0
        self.show_tab_order()

    def stop_tab_order(self):
        self.tab_order_next = None
        self.show_tab_order()

    def show_tab_order(self):
        """Number each control Tab reaches; those clicked this time are green, the rest blue.
        (Those on a TabStrip page that isn't showing get theirs when it's shown: click its tab.)"""
        for badge in self._badges:
            badge.destroy()
        self._badges = []
        if self.tab_order_next is None:
            return
        self.canvas.update_idletasks()
        for spec in self.app.tab_stops():
            control = self.controls[spec["name"]]
            if not control.widget.winfo_viewable():
                continue  # (on a page that isn't showing)
            x, y = self._on_canvas(control)
            done = spec["tabindex"] < self.tab_order_next
            badge = tk.Label(self.canvas, text=str(spec["tabindex"]), bg="#208020" if done else "#000080", fg="white",
                             padx=scaling.px(3), pady=0, cursor="hand2")
            badge.place(x=x, y=y)
            badge.bind("<ButtonPress-1>", lambda e, c=control: self._tab_order_click(c))
            tooltips.tip(badge, f"{control.name}: number {spec['tabindex']} in the Tab order"
                         + (" (set this round)" if done else "")
                         + ".\nClick the controls in the order Tab should visit them (green: done); Esc when finished.")
            self._badges.append(badge)

    def _tab_order_click(self, control):
        stops = [s["name"] for s in self.app.tab_stops()]
        if control.name not in stops:
            self.bell()
            return "break"
        self.app.set_tab_index(control.name, self.tab_order_next)
        self.tab_order_next = (self.tab_order_next + 1) % len(stops)
        self.show_tab_order()
        return "break"

    def _canvas_press(self, e):
        self.canvas.focus_set()
        if self.tab_order_next is not None:
            return "break"
        if self.app.toolbox.tool:
            return self._start_band(e)
        self._lasso = (e.x_root, e.y_root, bool(e.state & _CONTROL_KEY), None, None)

    def _control_press(self, e, control):
        self.canvas.focus_set()
        page = page_at(control, e.x_root, e.y_root)
        if page is not None:  # a TabStrip's tab: work on its page
            show_page(control, page)
        if self.tab_order_next is not None:
            if page is not None:  # (and number what's on it)
                self.show_tab_order()
            else:
                self._tab_order_click(control)
            return "break"
        if self.app.toolbox.tool:
            return self._start_band(e)
        if e.state & _CONTROL_KEY:
            if control.is_container:  # Ctrl+drag inside a Frame boxes the controls in it (as in VB)
                self._lasso = (e.x_root, e.y_root, False, control, control.name)
            else:
                self.app.toggle_selected(control.name)
            return "break"
        if control.name not in self.app.selection:
            self.app.select(control.name)
        return self._start_drag(e, "move", control)

    def _control_double(self, control):
        self.app.goto_handler(control.name, control.default_event)
        return "break"

    def _motion(self, e):
        if self._grid_drag:
            self._grid_drag_motion(e)
        elif self._band:
            self._band_motion(e, self._band)
        elif self._drag:
            self._drag_motion(e, self._drag)
        elif self._lasso:
            x0, y0 = self._lasso[0] - self.canvas.winfo_rootx(), self._lasso[1] - self.canvas.winfo_rooty()
            x1, y1 = e.x_root - self.canvas.winfo_rootx(), e.y_root - self.canvas.winfo_rooty()
            self._draw_rect(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
        return "break"

    def _release(self, e):
        if self._grid_drag:
            self._grid_drag_release()
        elif self._band:
            self._band_release(e, self._band)
        elif self._drag:
            self._drag_release(self._drag)
        elif self._lasso:
            self._lasso_release(e, self._lasso)
        return "break"

    def _lasso_release(self, e, lasso):
        """Select the controls the box touches that are on the form, or in the Frame it was
        drawn in (Ctrl on the form: add them)."""
        x0, y0, adding, container, toggle = lasso
        self._lasso = None
        for line in self.band:
            line.place_forget()
        left, top, right, bottom = min(x0, e.x_root), min(y0, e.y_root), max(x0, e.x_root), max(y0, e.y_root)
        if max(right - left, bottom - top) < scaling.px(3):
            if toggle:
                self.app.toggle_selected(toggle)  # just a Ctrl+click on a Frame
            elif not adding:
                self.app.select(FORM)  # just a click on the form
            return
        inside = container.name if container else None

        def touches(c):
            w = c.widget
            if not w.winfo_viewable():
                return False  # (on a TabStrip page that isn't showing)
            x, y = w.winfo_rootx(), w.winfo_rooty()
            return x < right and x + w.winfo_width() > left and y < bottom and y + w.winfo_height() > top

        touched = [c.name for c in self.controls.values()
                   if self.app.design.control(c.name).get("container") == inside and touches(c)]
        if adding:
            touched = [n for n in self.app.selection if n in self.controls] + [n for n in touched if n not in self.app.selection]
        self.app.select_many(touched)

    def _arrow(self, dx, dy, resize):
        if resize:
            self.app.nudge(dwidth=dx, dheight=dy)
        else:
            self.app.nudge(dx=dx, dy=dy)
        if self.app.selection:
            self.see(self.app.selection[-1])
        return "break"

    # ----- drawing new controls -----

    def _origin(self, container):
        """Screen position of (0, 0) inside a container, or on the form for None."""
        widget = self.canvas if container is None else container.inner
        return widget.winfo_rootx(), widget.winfo_rooty()

    def _container_at(self, x_root, y_root):
        """The innermost Frame under a screen point, or None for the form itself."""
        best, best_area = None, None
        for control in self.controls.values():
            if not control.is_container:
                continue
            inner = control.inner
            if not inner.winfo_viewable():
                continue  # (on a TabStrip page that isn't showing)
            x, y, w, h = inner.winfo_rootx(), inner.winfo_rooty(), inner.winfo_width(), inner.winfo_height()
            if x <= x_root < x + w and y <= y_root < y + h and (best_area is None or w * h < best_area):
                best, best_area = control, w * h
        return best

    def _local(self, container, e):
        ox, oy = self._origin(container)
        return snap(scaling.units(e.x_root - ox)), snap(scaling.units(e.y_root - oy))

    def _start_band(self, e):
        container = self._container_at(e.x_root, e.y_root)
        x, y = self._local(container, e)
        self._band = (container, x, y)
        self._draw_band(container, x, y, x, y)
        return "break"

    def _draw_band(self, container, x0, y0, x1, y1):
        ox, oy = self._origin(container)
        left, top, right, bottom = map(scaling.px, (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
        self._draw_rect(left + ox - self.canvas.winfo_rootx(), top + oy - self.canvas.winfo_rooty(),
                        right - left, bottom - top)

    def _draw_rect(self, left, top, w, h):
        """Show a rectangle on the canvas: four thin lines that stay above the controls."""
        thin = scaling.line(1)
        lines = [(left, top, w + thin, thin), (left, top + h, w + thin, thin),
                 (left, top, thin, h + thin), (left + w, top, thin, h + thin)]
        for line, (x, y, lw, lh) in zip(self.band, lines):
            line.place(x=x, y=y, width=lw, height=lh)
            line.lift()

    def _band_motion(self, e, band):
        container, x0, y0 = band
        self._draw_band(container, x0, y0, *self._local(container, e))

    def _band_release(self, e, band):
        container, x0, y0 = band
        self._band = None
        for line in self.band:
            line.place_forget()
        x1, y1 = self._local(container, e)
        tool = self.app.toolbox.tool
        self.app.toolbox.reset()
        name = container.name if container else None
        if abs(x1 - x0) < GRID or abs(y1 - y0) < GRID:
            self.app.add_control(tool, x0, y0, container=name)  # a click, not a drag: use the default size
        else:
            self.app.add_control(tool, min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0), container=name)

    # ----- moving and resizing -----

    def _start_drag(self, e, kind, control=None):
        """Start moving the selection (dragging one of its controls) or resizing one control."""
        control = control or self.controls[self.app.selected]
        grid = grid_of(control)
        if grid is not None:
            # In a Grid, dragging chooses cells: a move goes to the cell under the mouse, and the
            # bottom and right handles stretch over more rows and columns.
            if kind != "move" and (kind[0] == 0 or kind[1] == 0):
                return "break"
            self._grid_drag = [kind, control, grid, None]
            return "break"
        if kind != "move" and not control.resizable:
            return "break"
        moving = [self.controls[n] for n in self.app.selection if n in self.controls] if kind == "move" else [control]
        if control not in moving:
            moving = [control]
        originals = {c.name: (c.left, c.top, c.width, c.height) for c in moving}
        self._drag = (kind, control, e.x_root, e.y_root, originals)
        return "break"

    def _drag_motion(self, e, drag):
        kind, control, x0, y0, originals = drag
        left, top, width, height = originals[control.name]
        dx, dy = scaling.units(e.x_root - x0), scaling.units(e.y_root - y0)
        if kind == "move":
            # Snap the control being dragged; the others keep their places relative to it.
            dx, dy = snap(left + dx) - left, snap(top + dy) - top
            for name, (l, t, _, _) in originals.items():
                self.controls[name].left, self.controls[name].top = l + dx, t + dy
        else:
            fx, fy = kind
            right, bottom = left + width, top + height
            if fx == 0:
                left = min(snap(left + dx), right - GRID)
            elif fx == 1:
                right = max(snap(right + dx), left + GRID)
            if fy == 0:
                top = min(snap(top + dy), bottom - GRID)
            elif fy == 1:
                bottom = max(snap(bottom + dy), top + GRID)
            control.left, control.top = left, top
            control.width, control.height = right - left, bottom - top
        self.show_selection()

    def _drag_release(self, drag):
        kind, pressed, _, _, originals = drag
        self._drag = None
        changed = {}
        for name, before in originals.items():
            control = self.controls[name]
            after = (control.left, control.top, control.width, control.height)
            if after != before:
                changed[name] = after
        if changed:
            self.app.set_geometries(changed)
        elif kind == "move" and len(originals) > 1:
            # Pressing a control in a multiple selection keeps it, so the group can be dragged;
            # just clicking it (no drag) selects that control alone.
            self.app.select(pressed.name)

    # ----- in a Grid: dragging chooses cells -----

    def _grid_drag_motion(self, e):
        kind, control, grid, _ = self._grid_drag
        row, column = grid.cell_at(scaling.units(e.x_root - grid.inner.winfo_rootx()),
                                   scaling.units(e.y_root - grid.inner.winfo_rooty()))
        if kind == "move":
            target = (row, column, control.rowspan, control.columnspan)
        else:
            fx, fy = kind
            target = (control.row, control.column,
                      max(1, row - control.row + 1) if fy == 1 else control.rowspan,
                      max(1, column - control.column + 1) if fx == 1 else control.columnspan)
        self._grid_drag[3] = target
        try:
            x, y, width, height = scaling.box(grid.cell_box(*target))
        except IndexError:  # past the last cell
            return
        self._draw_rect(x + grid.inner.winfo_rootx() - self.canvas.winfo_rootx(),
                        y + grid.inner.winfo_rooty() - self.canvas.winfo_rooty(), width, height)

    def _grid_drag_release(self):
        kind, control, _, target = self._grid_drag
        self._grid_drag = None
        for line in self.band:
            line.place_forget()
        if target is None:
            return
        row, column, rowspan, columnspan = target
        changes = {}
        if kind == "move":
            down, across = row - control.row, column - control.column
            for name in self.app.selection:
                moving = self.controls.get(name)
                if moving is not None and (down or across):
                    changes[name] = {"row": max(0, moving.row + down), "column": max(0, moving.column + across)}
        elif (rowspan, columnspan) != (control.rowspan, control.columnspan):
            changes[control.name] = {"rowspan": rowspan, "columnspan": columnspan}
        if changes:
            self.app.set_cells(changes)

    # ----- resizing the form -----

    def _form_handle_press(self, e):
        design = self.app.design
        self._form_drag = (e.x_root, e.y_root, design.width, design.height)
        self._resizing_form = True

    def _form_handle_motion(self, e):
        x0, y0, width, height = self._form_drag
        self.canvas.configure(
            width=scaling.px(max(GRID * 8, snap(width + scaling.units(e.x_root - x0)))),
            height=scaling.px(max(GRID * 4, snap(height + scaling.units(e.y_root - y0)))),
        )

    def _form_handle_release(self, _):
        self._resizing_form = False
        self.app.set_form_size(*(round(scaling.units(int(self.canvas.cget(side)))) for side in ("width", "height")))
        self.update_idletasks()
        self._fit_scrolling()  # (smaller: not left scrolled past its end)


def _follow_size(spec, control):
    """A control that sizes itself (an autosized Image) decides its size; the design follows."""
    if not control.resizable:
        for prop in ("width", "height"):
            if prop in spec:
                spec[prop] = getattr(control, prop)
