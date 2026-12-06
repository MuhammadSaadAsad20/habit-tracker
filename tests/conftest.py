"""Fixtures shared by the window tests."""

import tkinter

import pytest


@pytest.fixture(scope="session")
def tk():
    """One hidden Tk for the whole run: creating several in one process is flaky on Windows."""
    try:
        tk = tkinter.Tk()
    except tkinter.TclError:
        pytest.skip("no display available")
    tk.withdraw()
    yield tk
    tk.destroy()


@pytest.fixture
def root(tk):
    """A fresh hidden top-level window for one test."""
    root = tkinter.Toplevel(tk)
    root.withdraw()
    yield root
    root.destroy()
