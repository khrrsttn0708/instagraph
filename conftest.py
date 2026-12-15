"""Shared pytest setup: headless matplotlib, figures closed after each test/doctest."""
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _close_figures():
    """Close figures created by a test or doctest."""
    yield
    plt.close("all")
