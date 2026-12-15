"""Built-in example data: no real people inside.

* :func:`demo_graph` - a tiny graph with a known answer, used in the docstrings;
* :func:`sample_graph` - generated exports of three friends (``anna``,
  ``max`` and ``kate``) shipped with the package.
"""
from __future__ import annotations

from pathlib import Path

from .graph import SocialGraph
from .loader import Export
from .validation import check_choice

SAMPLE_ACCOUNTS = ("anna", "max", "kate", "max_last_year")


def sample_dir() -> Path:
    """Folder with the generated sample exports.

    Returns
    -------
    pathlib.Path
        ``.../instagraph/data/sample`` with one sub-folder per account.

    Examples
    --------
    >>> sorted(p.name for p in sample_dir().iterdir())
    ['anna', 'kate', 'max', 'max_last_year']
    """
    return Path(__file__).resolve().parent / "data" / "sample"


def sample_export_path(name: str) -> Path:
    """Path of one sample export.

    Parameters
    ----------
    name : {"anna", "max", "kate", "max_last_year"}
        The account. ``max_last_year`` is max's export made with the date
        range "Last year" (incomplete on purpose).

    Returns
    -------
    pathlib.Path
        Folder with ``followers_1.json`` and ``following.json``.

    Raises
    ------
    ValueError
        If ``name`` is not a sample account.

    Examples
    --------
    >>> sample_export_path("kate").name
    'kate'
    """
    return sample_dir() / check_choice(name, SAMPLE_ACCOUNTS, "name")


def sample_graph() -> SocialGraph:
    """Graph of the three sample friends ``anna``, ``max`` and ``kate``.

    Returns
    -------
    SocialGraph
        anna and max follow each other, anna and kate follow each other,
        max follows kate but kate doesn't follow max back.

    Examples
    --------
    >>> g = sample_graph()
    >>> g.owners
    ['anna', 'max', 'kate']
    >>> g.is_mutual("anna", "max"), g.is_mutual("max", "kate")
    (True, False)
    """
    graph = SocialGraph()
    for name in ("anna", "max", "kate"):
        graph.add_export(sample_export_path(name), owner=name)
    return graph


def demo_graph() -> SocialGraph:
    """Tiny two-account graph used in the documentation examples.

    ======  ==================================  ==========  ====================
    owner   friends (mutual follow)             fans        doesn't follow back
    ======  ==================================  ==========  ====================
    anna    bob, carl, dina, max                eve         star
    max     anna, bob, fred, gina               hugo        carl, star
    ======  ==================================  ==========  ====================

    Returns
    -------
    SocialGraph
        A new graph every call.

    Examples
    --------
    >>> demo_graph().mutuals("anna")
    ['bob', 'carl', 'dina', 'max']
    """
    graph = SocialGraph()
    graph.add(Export("anna",
                     followers={u: 0 for u in ("bob", "carl", "dina", "eve", "max")},
                     following={u: 0 for u in ("bob", "carl", "dina", "star", "max")}))
    graph.add(Export("max",
                     followers={u: 0 for u in ("bob", "fred", "gina", "hugo", "anna")},
                     following={u: 0 for u in ("bob", "fred", "gina", "star", "carl", "anna")}))
    return graph
