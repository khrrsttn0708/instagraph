"""Matplotlib pictures of a :class:`~instagraph.SocialGraph`.

Every function returns the :class:`matplotlib.figure.Figure`, so you can
``fig.savefig("graph.png")``. In Jupyter the figure is shown automatically.
"""
from __future__ import annotations

import math
import random
from typing import Optional, Sequence, Tuple

import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyBboxPatch

from .graph import SocialGraph
from .validation import check_bool, check_choice, check_size, normalize_username

OWNER_COLORS = ["#E1306C", "#1D9BF0", "#F59E0B", "#10B981", "#6366F1"]
SHARED_COLOR = "#8B5CF6"
FRIEND_COLOR = "#22C55E"
FAN_COLOR = "#F59E0B"
NOT_BACK_COLOR = "#CBD5E1"
TEXT = "#1F2937"
MUTED = "#6B7280"
FADED = "#E5E7EB"
RINGS = ("mutuals", "fans", "not_following_back")


def _check_graph(graph) -> SocialGraph:
    """Raise TypeError unless ``graph`` is a SocialGraph."""
    if not isinstance(graph, SocialGraph):
        raise TypeError(f"graph must be a SocialGraph, not {type(graph).__name__}")
    return graph


def owner_color(graph: SocialGraph, user: str) -> str:
    """Colour used for a loaded account in every picture.

    Parameters
    ----------
    graph : SocialGraph
        The graph.
    user : str
        Username.

    Returns
    -------
    str
        Hex colour; dark grey for people who are not loaded accounts.

    Examples
    --------
    >>> from instagraph.datasets import demo_graph
    >>> owner_color(demo_graph(), "anna"), owner_color(demo_graph(), "bob")
    ('#E1306C', '#1F2937')
    """
    _check_graph(graph)
    user = normalize_username(user, "user")
    owners = graph.owners
    return OWNER_COLORS[owners.index(user) % len(OWNER_COLORS)] if user in owners else TEXT


def _figure(ax, size):
    """New figure (or the one of ``ax``) with a clean, equal-aspect axis."""
    if ax is None:
        fig, ax = plt.subplots(figsize=check_size(size))
    else:
        fig = ax.figure
    ax.set_axis_off()
    ax.set_aspect("equal")
    return fig, ax


def _title(ax, title: str, subtitle: str = "") -> None:
    """Bold left-aligned title with a grey subtitle."""
    ax.set_title(title, loc="left", fontsize=17, fontweight="bold", color=TEXT, pad=26)
    if subtitle:
        ax.text(0, 1.01, subtitle, transform=ax.transAxes, fontsize=11, color=MUTED, va="bottom")


def _badge(ax, x, y, text, color, size=11, zorder=6):
    """White text on a rounded coloured label."""
    ax.text(x, y, text, ha="center", va="center", fontsize=size, fontweight="bold", color="white",
            zorder=zorder, bbox=dict(boxstyle="round,pad=0.45", facecolor=color, edgecolor="white", lw=2))


def _legend(ax, items, ncol=None):
    """Legend under the picture: (label, colour, count) items."""
    handles = [Line2D([], [], marker="o", ls="", markersize=10, markerfacecolor=c, markeredgecolor="white",
                      label=f"{label}  ({count})") for label, c, count in items]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.0), frameon=False,
              ncol=ncol or len(items), fontsize=10.5, labelcolor=TEXT, handletextpad=0.3, columnspacing=1.6)


# ---------------------------------------------------------------- one account

def plot_user(graph: SocialGraph, user: str, ax=None, show: Sequence[str] = RINGS,
              labels: bool = False, figsize: Tuple[float, float] = (9, 9.6)):
    """Rings around ``user``.

    Inner ring - friends (mutual follow), middle - fans (follow ``user``,
    not followed back), outer - people who don't follow ``user`` back.

    Parameters
    ----------
    graph : SocialGraph
        The graph.
    user : str
        Username in the graph.
    ax : matplotlib.axes.Axes, optional
        Draw into this axis instead of a new figure.
    show : sequence of {"mutuals", "fans", "not_following_back"}, optional
        Which rings to draw.
    labels : bool, optional
        Write the friends' usernames.
    figsize : (float, float), optional
        Size of a new figure in inches.

    Returns
    -------
    matplotlib.figure.Figure

    Raises
    ------
    ValueError
        If ``show`` is empty or contains an unknown ring.

    Examples
    --------
    >>> from instagraph.datasets import demo_graph
    >>> fig = plot_user(demo_graph(), "anna", show=("mutuals",), labels=True)
    >>> fig.axes[0].get_title(loc="left")
    '@anna'
    """
    _check_graph(graph)
    check_bool(labels, "labels")
    if isinstance(show, str) or not show:
        raise ValueError(f"show must be a non-empty sequence of {list(RINGS)}")
    for ring in show:
        check_choice(ring, RINGS, "show item")
    summary = graph.summary(user)
    rings = [
        ("mutuals", "Friends (mutual follow)", FRIEND_COLOR, summary.mutuals, 1.0),
        ("fans", f"Follow @{summary.user} only", FAN_COLOR, summary.fans, 1.6),
        ("not_following_back", "Don't follow back", NOT_BACK_COLOR, summary.not_following_back, 2.2),
    ]
    rings = [r for r in rings if r[0] in show]
    fig, ax = _figure(ax, figsize)
    rng = random.Random(7)

    for key, label, color, people, radius in rings:
        n = len(people)
        for i, person in enumerate(people):
            angle = 2 * math.pi * i / max(n, 1) + radius
            r = radius + rng.uniform(-0.12, 0.12)
            x, y = r * math.cos(angle), r * math.sin(angle)
            ax.plot([0, x], [0, y], color=color, lw=0.5, alpha=0.25, zorder=1)
            ax.scatter(x, y, s=34 if key == "mutuals" else 22, color=color, edgecolors="white",
                       linewidths=0.6, zorder=3)
            if labels and key == "mutuals":
                deg = math.degrees(angle) % 360
                flip = 90 < deg < 270
                ax.text(x * 1.06, y * 1.06, person, fontsize=6.5, color=TEXT, zorder=4,
                        rotation=deg - 180 if flip else deg, rotation_mode="anchor",
                        ha="right" if flip else "left", va="center")

    color = owner_color(graph, summary.user)
    ax.add_patch(Circle((0, 0), 0.2, color=color, zorder=5))
    _badge(ax, 0, -0.42, f"@{summary.user}", color, size=12)
    lim = max(r[4] for r in rings) + (0.65 if labels else 0.3)
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    _title(ax, f"@{summary.user}",
           f"{summary.followers} followers · {summary.following} following · {len(summary.mutuals)} friends")
    _legend(ax, [(label, c, len(people)) for _, label, c, people, _ in rings])
    if summary.incomplete:
        ax.text(0.5, -0.07, "! Followers list is incomplete (export made for a limited date range)",
                transform=ax.transAxes, ha="center", fontsize=10, color="#B45309")
    return fig


# ---------------------------------------------------------------- all accounts

def _owner_positions(owners):
    """Fixed positions of the loaded accounts: a line for two, a circle for more."""
    if len(owners) == 1:
        return {owners[0]: (0.0, 0.0)}
    if len(owners) == 2:
        return {owners[0]: (-1.0, 0.0), owners[1]: (1.0, 0.0)}
    return {o: (1.2 * math.cos(2 * math.pi * i / len(owners) + math.pi / 2),
                1.2 * math.sin(2 * math.pi * i / len(owners) + math.pi / 2)) for i, o in enumerate(owners)}


def plot_mutual_graph(graph: SocialGraph, highlight: Optional[Tuple[str, str]] = None,
                      labels: bool = False, ax=None, figsize: Tuple[float, float] = (12, 8.5),
                      seed: int = 42):
    """All loaded accounts with their friends (mutual follows only).

    People who are friends with only one account get that account's colour,
    shared friends are purple.

    Parameters
    ----------
    graph : SocialGraph
        Graph with at least one export.
    highlight : (str, str), optional
        ``(user, via)``: light up the people ``user`` can meet through ``via``.
    labels : bool, optional
        Write the usernames of the (highlighted) people.
    ax : matplotlib.axes.Axes, optional
        Draw into this axis.
    figsize : (float, float), optional
        Size of a new figure in inches.
    seed : int, optional
        Random seed of the layout (same seed - same picture).

    Returns
    -------
    matplotlib.figure.Figure

    Raises
    ------
    ValueError
        If no export is loaded or ``highlight`` is not a pair.

    Examples
    --------
    >>> from instagraph.datasets import demo_graph
    >>> fig = plot_mutual_graph(demo_graph(), highlight=("max", "anna"))
    >>> fig.axes[0].get_title(loc="left")
    'Who @max can meet through @anna'
    """
    _check_graph(graph)
    check_bool(labels, "labels")
    if not graph.exports:
        raise ValueError("load at least one export first")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise TypeError("seed must be an int")
    lit = None
    if highlight is not None:
        if not isinstance(highlight, (tuple, list)) or len(highlight) != 2:
            raise ValueError("highlight must be a pair (user, via)")
        highlight = tuple(normalize_username(u, "highlight user") for u in highlight)
        lit = set(graph.friends_through(*highlight))

    M = graph.mutual_graph()
    owners = [o for o in graph.owners if o in M]
    fixed = _owner_positions(owners)
    pos = nx.spring_layout(M, pos=fixed, fixed=owners, seed=seed,
                           k=1.6 / math.sqrt(max(M.number_of_nodes(), 1)), iterations=120)

    groups = {o: [] for o in owners}
    shared = []
    for node in M:
        if node in graph.exports:
            continue
        friends_with = [o for o in owners if M.has_edge(node, o)]
        (shared if len(friends_with) > 1 else groups[friends_with[0]]).append(node)

    fig, ax = _figure(ax, figsize)
    for a, b in M.edges:
        if a in graph.exports and b in graph.exports:
            ax.plot(*zip(pos[a], pos[b]), color=TEXT, lw=2.5, alpha=0.6, zorder=1)
            continue
        on = lit is None or a in lit or b in lit
        color = owner_color(graph, a if a in graph.exports else b)
        ax.plot(*zip(pos[a], pos[b]), color=color, lw=0.6, alpha=0.35 if on else 0.06, zorder=1)

    def draw(nodes, color, size):
        """Draw a group of friends; size grows with the in-degree."""
        for node in nodes:
            on = lit is None or node in lit
            grown = size * (0.6 + 0.4 * graph.G.in_degree(node))   # more followers in the graph - bigger
            if lit is not None and on:          # highlight: everybody lit has the colour of `via`
                color_now = owner_color(graph, highlight[1])
            else:
                color_now = color if on else FADED
            ax.scatter(*pos[node], s=grown, color=color_now, edgecolors="white",
                       linewidths=0.8, zorder=3 if on else 2)
            if labels and on:
                ax.annotate(node, pos[node], xytext=(0, 5), textcoords="offset points", ha="center",
                            fontsize=6.5, color=TEXT, zorder=4)

    for owner in owners:
        draw(groups[owner], owner_color(graph, owner), 40)
    draw(shared, SHARED_COLOR, 70)
    for owner in owners:
        ax.scatter(*pos[owner], s=900, color=owner_color(graph, owner), edgecolors="white",
                   linewidths=3, zorder=5)
        _badge(ax, pos[owner][0], pos[owner][1] - 0.13, f"@{owner}", owner_color(graph, owner))

    xs, ys = zip(*pos.values())
    ax.set_xlim(min(xs) - 0.15, max(xs) + 0.15)
    ax.set_ylim(min(ys) - 0.2, max(ys) + 0.12)
    ax.set_aspect("auto")

    if highlight:
        _title(ax, f"Who @{highlight[0]} can meet through @{highlight[1]}",
               f"{len(lit)} friends of @{highlight[1]} whom @{highlight[0]} doesn't follow yet")
    else:
        _title(ax, "Friends of everyone together", "only mutual follows · purple = shared friends")
    if highlight:   # only the lit people keep their colour, everybody else is grey
        others = M.number_of_nodes() - len(owners) - len(lit)
        items = [(f"@{highlight[0]} can meet through @{highlight[1]}", owner_color(graph, highlight[1]),
                  len(lit)), ("other friends (faded)", "#C3C8CF", others)]
    else:
        items = [(f"Only @{o}'s friends", owner_color(graph, o), len(groups[o])) for o in owners]
        items.append(("Shared friends", SHARED_COLOR, len(shared)))
    _legend(ax, items)
    return fig


# ---------------------------------------------------------------- two accounts

def plot_pair(graph: SocialGraph, a: str, b: str, figsize: Tuple[float, float] = (11, 6.2)):
    """Infographic for two accounts.

    Two overlapping circles of friends (only ``a``, shared, only ``b``) and how
    many people each of them can get to know through the other.

    Parameters
    ----------
    graph : SocialGraph
        The graph.
    a, b : str
        Two different users in the graph.
    figsize : (float, float), optional
        Size of the figure in inches.

    Returns
    -------
    matplotlib.figure.Figure

    Examples
    --------
    >>> from instagraph.datasets import demo_graph
    >>> fig = plot_pair(demo_graph(), "anna", "max")
    >>> fig.axes[0].get_title(loc="left")
    '@anna & @max'
    """
    _check_graph(graph)
    r = graph.compare(a, b)
    ca, cb = owner_color(graph, r.a), owner_color(graph, r.b)
    only_a = len(set(graph.mutuals(r.a)) - set(r.shared_friends) - {r.b})
    only_b = len(set(graph.mutuals(r.b)) - set(r.shared_friends) - {r.a})

    fig, ax = plt.subplots(figsize=check_size(figsize))
    ax.set_axis_off()
    ax.set_xlim(-3.3, 3.3)
    ax.set_ylim(-2.35, 1.75)
    ax.set_aspect("equal")

    for x, color in ((-0.75, ca), (0.75, cb)):
        ax.add_patch(Circle((x, 0.15), 1.25, facecolor=color, alpha=0.16, edgecolor=color, lw=2.5))
    for x, number, color, text in ((-1.35, only_a, ca, f"only @{r.a}'s\nfriends"),
                                   (0, len(r.shared_friends), SHARED_COLOR, "shared\nfriends"),
                                   (1.35, only_b, cb, f"only @{r.b}'s\nfriends")):
        ax.text(x, 0.25, str(number), ha="center", fontsize=34 if x == 0 else 30,
                fontweight="bold", color=color)
        ax.text(x, -0.05, text, ha="center", va="top", fontsize=9.5, color=MUTED)
    _badge(ax, -0.75, 1.55, f"@{r.a}", ca, size=12)
    _badge(ax, 0.75, 1.55, f"@{r.b}", cb, size=12)

    def card(x, number, who, via, color):
        """Draw one "can meet through" card."""
        ax.add_patch(FancyBboxPatch((x - 1.5, -2.25), 3.0, 0.95, boxstyle="round,pad=0.02,rounding_size=0.15",
                                    facecolor="white", edgecolor=color, lw=2))
        ax.text(x - 1.08, -1.77, str(number), fontsize=24, fontweight="bold", color=color,
                va="center", ha="center")
        ax.text(x - 0.62, -1.62, f"people @{who}", fontsize=10.5, fontweight="bold",
                color=TEXT, va="center")
        ax.text(x - 0.62, -1.92, f"can meet through @{via}", fontsize=10, color=MUTED, va="center")

    card(-1.65, len(r.b_via_a), r.b, r.a, ca)
    card(1.65, len(r.a_via_b), r.a, r.b, cb)

    relation = ("follow each other" if r.mutual else f"@{r.a} follows @{r.b}" if r.a_follows_b
                else f"@{r.b} follows @{r.a}" if r.b_follows_a else "don't follow each other")
    ax.set_title(f"@{r.a} & @{r.b}", loc="left", fontsize=17, fontweight="bold", color=TEXT, pad=26)
    ax.text(0, 1.01, f"{relation} · {len(r.common_followers)} common followers · "
            f"{len(r.common_following)} common following", transform=ax.transAxes, fontsize=11, color=MUTED)
    return fig


# ---------------------------------------------------------------- statistics

def plot_degree_histogram(graph: SocialGraph, figsize: Tuple[float, float] = (11, 4)):
    """How many loaded accounts follow a person / a person follows.

    Parameters
    ----------
    graph : SocialGraph
        Graph with at least one export.
    figsize : (float, float), optional
        Size of the figure in inches.

    Returns
    -------
    matplotlib.figure.Figure
        Two bar charts: in-degree and out-degree of people (owners excluded).

    Examples
    --------
    >>> from instagraph.datasets import demo_graph
    >>> len(plot_degree_histogram(demo_graph()).axes)
    2
    """
    _check_graph(graph)
    if not graph.exports:
        raise ValueError("load at least one export first")
    people = [n for n in graph.G if n not in graph.exports]
    k = len(graph.owners)
    fig, axes = plt.subplots(1, 2, figsize=check_size(figsize))
    data = [
        ([graph.G.in_degree(p) for p in people], "Followed by how many of our accounts", OWNER_COLORS[0]),
        ([graph.G.out_degree(p) for p in people], "Follows how many of our accounts", OWNER_COLORS[1]),
    ]
    for ax, (degrees, title, color) in zip(axes, data):
        counts = [degrees.count(i) for i in range(k + 1)]
        bars = ax.bar(range(k + 1), counts, color=color, width=0.6)
        ax.bar_label(bars, color=TEXT, fontsize=10)
        ax.set_xticks(range(k + 1))
        ax.set_title(title, fontsize=12, color=TEXT, loc="left")
        ax.set_xlabel("number of loaded accounts", color=MUTED)
        ax.set_ylabel("people", color=MUTED)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    fig.tight_layout()
    return fig


def plot_timeline(graph: SocialGraph, user: str, freq: str = "Y",
                  figsize: Tuple[float, float] = (11, 4)):
    """New followers and following of a loaded account over time.

    Parameters
    ----------
    graph : SocialGraph
        The graph.
    user : str
        A loaded account.
    freq : {"M", "Q", "Y"}, optional
        Month, quarter or year.
    figsize : (float, float), optional
        Size of the figure in inches.

    Returns
    -------
    matplotlib.figure.Figure
        Grouped bars per period (see :func:`instagraph.stats.follow_timeline`).

    Examples
    --------
    >>> from instagraph.datasets import sample_graph
    >>> fig = plot_timeline(sample_graph(), "kate")
    >>> fig.axes[0].get_title(loc="left")
    '@kate: new follows per year'
    """
    from .stats import FREQUENCIES, follow_timeline
    table = follow_timeline(graph, user, freq)
    user = normalize_username(user, "user")
    fig, ax = plt.subplots(figsize=check_size(figsize))
    labels = [str(p) for p in table.index]
    x = range(len(labels))
    ax.bar([i - 0.2 for i in x], table["followers"], width=0.4, color=owner_color(graph, user),
           label="new followers")
    ax.bar([i + 0.2 for i in x], table["following"], width=0.4, color=NOT_BACK_COLOR,
           label="new following")
    ax.set_xticks(list(x), labels, rotation=45 if len(labels) > 12 else 0)
    ax.set_title(f"@{user}: new follows per {FREQUENCIES[freq]}", loc="left", fontsize=14,
                 fontweight="bold", color=TEXT)
    ax.legend(frameon=False)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    return fig


def plot_similarity(graph: SocialGraph, circle: str = "following",
                    figsize: Tuple[float, float] = (5.5, 4.5)):
    """Heatmap of the Jaccard similarity between the loaded accounts.

    Parameters
    ----------
    graph : SocialGraph
        Graph with at least two exports.
    circle : {"following", "followers", "mutuals"}, optional
        Which circle to compare.
    figsize : (float, float), optional
        Size of the figure in inches.

    Returns
    -------
    matplotlib.figure.Figure

    Examples
    --------
    >>> from instagraph.datasets import sample_graph
    >>> fig = plot_similarity(sample_graph(), "mutuals")
    >>> fig.axes[0].get_title(loc="left")
    'Similarity of mutuals (Jaccard)'
    """
    from .stats import similarity_matrix
    table = similarity_matrix(graph, circle)
    fig, ax = plt.subplots(figsize=check_size(figsize))
    image = ax.imshow(table.to_numpy(), cmap="RdPu", vmin=0, vmax=1)
    names = [f"@{o}" for o in table.index]
    ax.set_xticks(range(len(names)), names)
    ax.set_yticks(range(len(names)), names)
    for i in range(len(names)):
        for j in range(len(names)):
            value = table.iat[i, j]
            ax.text(j, i, f"{value:.2f}", ha="center", va="center",
                    color="white" if value > 0.6 else TEXT, fontsize=11)
    fig.colorbar(image, ax=ax, fraction=0.046)
    ax.set_title(f"Similarity of {circle} (Jaccard)", loc="left", fontsize=13, fontweight="bold", color=TEXT)
    fig.tight_layout()
    return fig
