"""The window's folding "Add habit" form: ttk widgets that fill in an AddForm.

It holds no rules: what to show comes from the Schedule choice and the Unit box,
and whether the input is acceptable is decided by the view model.
"""

import tkinter
from collections.abc import Callable
from tkinter import ttk

from habit_tracker.view_model import DAYS_A_WEEK, EVERY_DAY, ON_THESE_WEEKDAYS, AddForm

DAY_LABELS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
SCHEDULE_CHOICES = (
    (EVERY_DAY, "Every day"),
    (ON_THESE_WEEKDAYS, "On these weekdays"),
    (DAYS_A_WEEK, "N days a week"),
)


class AddHabitForm(ttk.Frame):
    """An "Add habit" button that unfolds and folds the form below it.

    `on_submit` gets the form as entered and returns whether the Habit was added;
    on success the form clears and folds, otherwise it stays as typed.
    """

    def __init__(self, parent, on_submit: Callable[[AddForm], bool], *, unfolded: bool):
        super().__init__(parent)
        self._on_submit = on_submit
        self.columnconfigure(0, weight=1)
        ttk.Button(self, text="Add habit", command=self.toggle).grid(row=0, column=0, sticky="w")

        self.name = tkinter.StringVar(self)
        self.schedule = tkinter.StringVar(self, EVERY_DAY)
        self.days = [tkinter.BooleanVar(self) for _ in DAY_LABELS]
        self.weekly_target = tkinter.StringVar(self)
        self.unit = tkinter.StringVar(self)
        self.daily_goal = tkinter.StringVar(self)

        self.body = ttk.Frame(self)
        self._build_body()
        self.schedule.trace_add("write", lambda *_: self._show_schedule_fields())
        self.unit.trace_add("write", lambda *_: self._enable_goal())
        self._show_schedule_fields()
        self._enable_goal()
        if unfolded:
            self.unfold()

    @property
    def unfolded(self) -> bool:
        return bool(self.body.winfo_manager())

    @property
    def weekdays_shown(self) -> bool:
        return bool(self.weekdays_box.winfo_manager())

    @property
    def weekly_target_shown(self) -> bool:
        return bool(self.weekly_target_box.winfo_manager())

    @property
    def goal_enabled(self) -> bool:
        return not self.goal_entry.instate(["disabled"])

    def toggle(self) -> None:
        if self.unfolded:
            self.fold()
        else:
            self.unfold()

    def submit(self) -> None:
        if self._on_submit(self._entered()):
            self._clear()
            self.fold()

    def unfold(self) -> None:
        self.body.grid(row=1, column=0, sticky="ew", pady=(6, 0))

    def fold(self) -> None:
        self.body.grid_remove()

    def _build_body(self) -> None:
        body = self.body
        ttk.Label(body, text="Name").grid(row=0, column=0, sticky="w", padx=(0, 8))
        ttk.Entry(body, textvariable=self.name, width=24).grid(row=0, column=1, sticky="w")

        ttk.Label(body, text="Schedule").grid(row=1, column=0, sticky="w", padx=(0, 8))
        choices = ttk.Frame(body)
        choices.grid(row=1, column=1, sticky="w")
        for value, text in SCHEDULE_CHOICES:
            button = ttk.Radiobutton(choices, text=text, value=value, variable=self.schedule)
            button.pack(side="left", padx=(0, 8))

        self.weekdays_box = ttk.Frame(body)
        for day, (label, var) in enumerate(zip(DAY_LABELS, self.days)):
            ttk.Checkbutton(self.weekdays_box, text=label, variable=var).grid(row=0, column=day, padx=(0, 4))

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
            schedule=self.schedule.get(),
            weekdays=frozenset(day for day, var in enumerate(self.days) if var.get()),
            weekly_target=self.weekly_target.get(),
            unit=self.unit.get(),
            daily_goal=self.daily_goal.get(),
        )

    def _clear(self) -> None:
        self.schedule.set(EVERY_DAY)
        for var in (self.name, self.weekly_target, self.unit, self.daily_goal):
            var.set("")
        for var in self.days:
            var.set(False)

    def _show_schedule_fields(self) -> None:
        for box, choice in ((self.weekdays_box, ON_THESE_WEEKDAYS), (self.weekly_target_box, DAYS_A_WEEK)):
            if self.schedule.get() == choice:
                box.grid(row=2, column=1, sticky="w", pady=2)
            else:
                box.grid_remove()

    def _enable_goal(self) -> None:
        self.goal_entry.state(["!disabled"] if self.unit.get().strip() else ["disabled"])
