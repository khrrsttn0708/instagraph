import matplotlib.pyplot as plt
import pytest
from matplotlib.figure import Figure

@pytest.mark.parametrize("draw", [
    lambda g: g.plot_user("anna"),
    lambda g: g.plot_user("anna", labels=True, show=("mutuals",)),
    lambda g: g.plot_mutual_graph(),
    lambda g: g.plot_mutual_graph(highlight=("max", "anna")),
    lambda g: g.plot_pair("anna", "max"),
    lambda g: g.plot_degree_histogram(),
])
def test_plots_return_figures(two_friends, draw, tmp_path):
    fig = draw(two_friends)
    assert isinstance(fig, Figure)
    fig.savefig(tmp_path / "out.png")
    plt.close(fig)
    assert (tmp_path / "out.png").stat().st_size > 1000

