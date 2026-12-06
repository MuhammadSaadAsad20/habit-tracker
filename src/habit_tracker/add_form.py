"""The window's folding "Add habit" form: ttk widgets that fill in an AddForm.

It holds no rules: whether it is open comes from the TodayView, which fields to
show and enable come from the AddForm, and whether the input is acceptable is
decided by the view model.
"""

import tkinter
from collections.abc import Callable
from tkinter import ttk

from habit_tracker.schedule import DAY_NAMES, ScheduleChoice
from habit_tracker.view_model import AddForm


class AddHabitForm(ttk.Frame):
    """An "Add habit" button with the form below it, shown while show(True) says so.

    `on_toggle` is the button's action. `on_submit` gets the form as entered and
    returns whether the Habit was added; on success the form clears, otherwise it
    stays as typed.
    """

    def __init__(self, parent, on_toggle: Callable[[], None], on_submit: Callable[[AddForm], bool]):
        super().__init__(parent)
        self._on_submit = on_submit
        self.columnconfigure(0, weight=1)
        ttk.Button(self, text="Add habit", command=on_toggle).grid(row=0, column=0, sticky="w")

        self.name = tkinter.StringVar(self)
        self.schedule = tkinter.StringVar(self)
        self.days = [tkinter.BooleanVar(self) for _ in DAY_NAMES]
        self.weekly_target = tkinter.StringVar(self)
        self.unit = tkinter.StringVar(self)
        self.daily_goal = tkinter.StringVar(self)

        self.body = ttk.Frame(self)
        self._build_body()
        self.schedule.trace_add("write", lambda *_: self._follow_form())
        self.unit.trace_add("write", lambda *_: self._follow_form())
        self._fill(AddForm())

    def show(self, is_open: bool) -> None:
        """Unfold the form below the button, or fold it away."""
        if is_open:
            self.body.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        else:
            self.body.grid_remove()

    def submit(self) -> None:
        if self._on_submit(self._entered()):
            self._fill(AddForm())

    def _build_body(self) -> None:
        body = self.body
        ttk.Label(body, text="Name").grid(row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(body, textvariable=self.name, width=24).grid(row=0, column=1, sticky="w")

        ttk.Label(body, text="Schedule").grid(row=1, column=0, sticky="w", padx=(0, 8))
        choices = ttk.Frame(body)
        choices.grid(row=1, column=1, sticky="w")
        for choice in ScheduleChoice:
            button = ttk.Radiobutton(choices, text=choice.value, value=choice.name, variable=self.schedule)
            button.pack(side="left", padx=(0, 8))

        self.weekdays_box = ttk.Frame(body)
        for day, (name, var) in enumerate(zip(DAY_NAMES, self.days)):
            ttk.Checkbutton(self.weekdays_box, text=name.title(), variable=var).grid(row=0, column=day, padx=(0, 4))

        self.weekly_target_box = ttk.Frame(body)
        ttk.Label(self.weekly_target_box, text="Days a week").pack(side="left", padx=(0, 8))
        target = ttk.Spinbox(self.weekly_target_box, from_=1, to=7, width=4, textvariable=self.weekly_target)
        target.pack(side="left")

        ttk.Label(body, text="Unit (optional)").grid(row=3, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(body, textvariable=self.unit, width=12).grid(row=3, column=1, sticky="w")
        ttk.Label(body, text="Daily goal (optional)").grid(row=4, column=0, sticky="w", padx=(0, 8))
        self.goal_entry = ttk.Entry(body, textvariable=self.daily_goal, width=8)
        self.goal_entry.grid(row=4, column=1, sticky="w")

        ttk.Button(body, text="Add", command=self.submit).grid(row=5, column=1, sticky="w", pady=(6, 0))
        for entry in body.winfo_children():
            if isinstance(entry, ttk.Entry):
                entry.bind("<Return>", lambda event: self.submit())

    def _entered(self) -> AddForm:
        return AddForm(
            name=self.name.get(),
            schedule=ScheduleChoice[self.schedule.get()],
            weekdays=frozenset(day for day, var in enumerate(self.days) if var.get()),
            weekly_target=self.weekly_target.get(),
            unit=self.unit.get(),
            daily_goal=self.daily_goal.get(),
        )

    def _fill(self, form: AddForm) -> None:
        self.name.set(form.name)
        self.schedule.set(form.schedule.name)
        for day, var in enumerate(self.days):
            var.set(day in form.weekdays)
        self.weekly_target.set(form.weekly_target)
        self.unit.set(form.unit)
        self.daily_goal.set(form.daily_goal)

    def _follow_form(self) -> None:
        """Show the chosen Schedule's fields; enable the Daily goal only with a Unit, else empty it."""
        form = self._entered()
        for box, shown in ((self.weekdays_box, form.shows_weekdays), (self.weekly_target_box, form.shows_weekly_target)):
            if shown:
                box.grid(row=2, column=1, sticky="w", pady=2)
            else:
                box.grid_remove()
        if self.daily_goal.get() != form.daily_goal_box:
            self.daily_goal.set(form.daily_goal_box)
        self.goal_entry.state(["!disabled"] if form.goal_enabled else ["disabled"])
