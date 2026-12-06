"""The desktop window: a thin ttk layer that draws a TodayView and wires its controls.

Run it with `habit-app` or `python -m habit_tracker.app`. All rules live in the
view model; this module only lays out widgets and passes clicks through.
"""

import tkinter
from tkinter import font, ttk

from habit_tracker.add_form import AddHabitForm
from habit_tracker.storage import default_db_path
from habit_tracker.view_model import AddForm, Row, TodayView

NO_HABITS_YET = "No habits yet"
GREY = "grey50"
RED = "red3"

# Columns of the report grid, shared by every row so they line up.
MARKER, NAME, PROGRESS, STREAK, CONTROLS = range(5)


class HabitWindow:
    """Today's Daily Report in a window: heading, add-form area, report, status line."""

    def __init__(self, root: tkinter.Tk, view: TodayView):
        self.root = root
        self.view = view
        root.title("Habit Tracker")
        root.minsize(420, 280)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(2, weight=1)
        self._style()

        self.heading = ttk.Label(root, style="Heading.TLabel")
        self.heading.grid(row=0, column=0, sticky="w", padx=12, pady=(12, 6))

        self.add_form = AddHabitForm(root, self._add_habit, unfolded=view.is_empty)
        self.add_form.grid(row=1, column=0, sticky="ew", padx=12)

        self.report = ttk.Frame(root)
        self.report.grid(row=2, column=0, sticky="nsew", padx=12, pady=6)
        self.report.columnconfigure(NAME, weight=1)

        self.status = ttk.Label(root, anchor="w")
        self.status.grid(row=3, column=0, sticky="ew", padx=12, pady=(0, 10))

        root.bind("<FocusIn>", self._on_focus_in)
        self.draw()

    def run_action(self, action) -> None:
        """Call a view model action (which sets the status and refreshes), then redraw."""
        action()
        self.draw()

    def _add_habit(self, form: AddForm) -> bool:
        """The add form's submit: add the Habit, redraw, and say whether it was added."""
        added = self.view.add_habit(form)
        self.draw()
        return added

    def draw(self) -> None:
        """Redraw everything from the view model's current state."""
        self.heading.configure(text=self.view.heading)
        for widget in self.report.winfo_children():
            widget.destroy()
        if self.view.is_empty:
            ttk.Label(self.report, text=NO_HABITS_YET).grid(row=0, column=0, columnspan=5, sticky="w")
        else:
            self._draw_report()
        self.status.configure(
            text=self.view.status, foreground=RED if self.view.status_is_error else ""
        )

    def _draw_report(self) -> None:
        grid_row = 0
        self._section("Due", grid_row)
        for row in self.view.due:
            grid_row += 1
            if row.measured:
                self._draw_measured_row(grid_row, row)
            else:
                self._draw_unmeasured_row(grid_row, row)
        if self.view.not_due:
            grid_row += 1
            self._section("Not due", grid_row, pady=(10, 2))
            for row in self.view.not_due:
                grid_row += 1
                self._draw_not_due_row(grid_row, row)

    def _section(self, title: str, grid_row: int, pady=(0, 2)) -> None:
        label = ttk.Label(self.report, text=title, style="Section.TLabel")
        label.grid(row=grid_row, column=0, columnspan=5, sticky="w", pady=pady)

    def _draw_unmeasured_row(self, grid_row: int, row: Row) -> None:
        """A due Habit without a Unit: ticking its checkbox checks in, unticking unchecks."""
        ticked = tkinter.BooleanVar(self.report, value=row.done)

        def toggle() -> None:
            action = self.view.check_in if ticked.get() else self.view.uncheck
            self.run_action(lambda: action(row.name))

        checkbox = ttk.Checkbutton(self.report, variable=ticked, command=toggle)
        checkbox.ticked = ticked  # keep the variable alive as long as the checkbox
        checkbox.grid(row=grid_row, column=MARKER, sticky="w", padx=(0, 12), pady=1)
        self._draw_row_text(grid_row, row)

    def _draw_measured_row(self, grid_row: int, row: Row) -> None:
        """A due Habit with a Unit: progress, plus an amount box and Add button (Enter works too)."""
        self._label(grid_row, MARKER, "[x]" if row.done else "[ ]")
        self._draw_row_text(grid_row, row)
        amount = ttk.Entry(self.report, width=8)
        amount.habit_name = row.name
        amount.grid(row=grid_row, column=CONTROLS, sticky="w", pady=1)
        add = ttk.Button(self.report, text="Add", width=5, command=lambda: self._log(row.name, amount))
        add.grid(row=grid_row, column=CONTROLS + 1, sticky="w", padx=(4, 0), pady=1)
        amount.bind("<Return>", lambda event: self._log(row.name, amount))

    def _log(self, name: str, amount: ttk.Entry) -> None:
        """Log the typed amount. A redraw rebuilds the row, so the box only keeps text on error."""
        typed = amount.get()
        self.run_action(lambda: self.view.log(name, typed))
        if self.view.status_is_error:
            self._refill_amount_box(name, typed)

    def _refill_amount_box(self, name: str, typed: str) -> None:
        for widget in self.report.grid_slaves(column=CONTROLS):
            if isinstance(widget, ttk.Entry) and getattr(widget, "habit_name", None) == name:
                widget.insert(0, typed)

    def _draw_not_due_row(self, grid_row: int, row: Row) -> None:
        done = " (Done)" if row.done else ""
        self._label(grid_row, NAME, row.name + done, foreground=GREY)
        self._label(grid_row, PROGRESS, row.progress, foreground=GREY)

    def _draw_row_text(self, grid_row: int, row: Row) -> None:
        self._label(grid_row, NAME, row.name)
        self._label(grid_row, PROGRESS, row.progress)
        self._label(grid_row, STREAK, row.streak)

    def _label(self, grid_row: int, column: int, text: str, **options) -> ttk.Label:
        label = ttk.Label(self.report, text=text, **options)
        label.grid(row=grid_row, column=column, sticky="w", padx=(0, 12), pady=1)
        return label

    def _on_focus_in(self, event) -> None:
        """Reload when the window regains focus, redrawing only if something changed.

        The event arrives for whichever widget takes focus, so it also fires when
        focus moves inside the window; redrawing only on change keeps that cheap
        and keeps a half-typed amount box from being wiped.
        """
        before = (self.view.heading, self.view.due, self.view.not_due)
        self.view.refresh()
        if (self.view.heading, self.view.due, self.view.not_due) != before:
            self.draw()

    def _style(self) -> None:
        base = font.nametofont("TkDefaultFont").actual()
        style = ttk.Style(self.root)
        style.configure("Heading.TLabel", font=(base["family"], 14, "bold"))
        style.configure("Section.TLabel", font=(base["family"], base["size"], "bold"))


def main() -> None:
    root = tkinter.Tk()
    HabitWindow(root, TodayView(default_db_path()))
    root.mainloop()


if __name__ == "__main__":
    main()
