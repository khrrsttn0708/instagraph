"""Statistics over a :class:`~instagraph.SocialGraph` (numpy, pandas, scipy).

* :func:`reciprocity` - how many of the people you follow follow you back;
* :func:`similarity_matrix` - Jaccard similarity of the accounts' circles;
* :func:`overlap_test` - is the overlap of two friend circles bigger than chance
  (hypergeometric test);
* :func:`follow_timeline` - new followers / following per month, quarter or year;
* :func:`degree_stats` - descriptive statistics of the degrees.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import networkx as nx
import numpy as np
import pandas as pd
from scipy.spatial.distance import pdist, squareform
from scipy.stats import hypergeom

from .graph import SocialGraph
from .validation import check_choice, check_positive_int, normalize_username, usernames

CIRCLES = ("following", "followers", "mutuals")
FREQUENCIES = {"M": "month", "Q": "quarter", "Y": "year"}


def _check_graph(graph) -> SocialGraph:
    """Raise TypeError unless ``graph`` is a SocialGraph with exports."""
    if not isinstance(graph, SocialGraph):
        raise TypeError(f"graph must be a SocialGraph, not {type(graph).__name__}")
    if not graph.exports:
        raise ValueError("the graph has no exports loaded")
    return graph


def reciprocity(graph: SocialGraph, user: Optional[str] = None) -> float:
    """Share of follows that are returned.

    Parameters
    ----------
    graph : SocialGraph
        The graph.
    user : str, optional
        If given: the share of people ``user`` follows who follow ``user``
        back. If omitted: the reciprocity of the whole graph (share of
        edges that have a reverse edge).

    Returns
    -------
    float
        A number from 0 to 1 (0 if ``user`` follows nobody).

    Raises
    ------
    TypeError
        If ``graph`` is not a :class:`~instagraph.SocialGraph`.
    UnknownUserError
        If ``user`` is not in the graph.

    Examples
    --------
    >>> from instagraph.datasets import demo_graph
    >>> g = demo_graph()
    >>> reciprocity(g, "anna")          # 4 of anna's 5 follows are returned
    0.8
    >>> round(reciprocity(g), 3)
    0.737
    """
    _check_graph(graph)
    if user is None:
        return float(nx.overall_reciprocity(graph.G))
    user = normalize_username(user, "user")
    following = graph.following(user)
    return len(graph.mutuals(user)) / len(following) if following else 0.0


def similarity_matrix(graph: SocialGraph, circle: str = "following") -> pd.DataFrame:
    """Jaccard similarity of the loaded accounts' circles.

    Every account is turned into a boolean vector over all people
    (``True`` = the person is in the account's circle); scipy's ``pdist``
    computes the Jaccard distance ``d`` and the similarity is ``1 - d``.

    Parameters
    ----------
    graph : SocialGraph
        Graph with at least two exports.
    circle : {"following", "followers", "mutuals"}, optional
        Which circle to compare.

    Returns
    -------
    pandas.DataFrame
        Square table owners x owners with values from 0 (nothing in common)
        to 1 (identical circles).

    Raises
    ------
    ValueError
        If fewer than two exports are loaded or ``circle`` is unknown.

    Examples
    --------
    >>> from instagraph.datasets import demo_graph
    >>> similarity_matrix(demo_graph(), "following").round(2)
          anna  max
    anna   1.0  0.5
    max    0.5  1.0
    """
    _check_graph(graph)
    check_choice(circle, CIRCLES, "circle")
    owners = graph.owners
    if len(owners) < 2:
        raise ValueError("load at least two exports to compare")
    people_of = {"following": graph.following, "followers": graph.followers,
                 "mutuals": graph.mutuals}[circle]
    circles = [set(people_of(o)) - set(owners) for o in owners]
    everyone = sorted(set().union(*circles))
    vectors = np.array([[p in c for p in everyone] for c in circles], dtype=bool)
    similarity = 1.0 - squareform(pdist(vectors, metric="jaccard"))
    return pd.DataFrame(similarity, index=owners, columns=owners)


@dataclass(frozen=True)
class OverlapResult:
    """Result of :func:`overlap_test`.

    Attributes
    ----------
    observed : int
        Shared friends.
    expected : float
        Shared friends expected by chance.
    p_value : float
        Probability to see at least ``observed`` shared friends by chance.

    Examples
    --------
    >>> r = OverlapResult(observed=14, expected=5.2, p_value=0.0004)
    >>> r.significant()
    True
    """

    observed: int
    expected: float
    p_value: float

    def significant(self, alpha: float = 0.05) -> bool:
        """``True`` if ``p_value < alpha``.

        Parameters
        ----------
        alpha : float, optional
            Significance level, between 0 and 1.

        Returns
        -------
        bool

        Raises
        ------
        ValueError
            If ``alpha`` is not between 0 and 1.

        Examples
        --------
        >>> OverlapResult(3, 2.9, 0.4).significant()
        False
        """
        if not isinstance(alpha, (int, float)) or not 0 < alpha < 1:
            raise ValueError("alpha must be between 0 and 1")
        return self.p_value < alpha


@usernames("a", "b")
def overlap_test(graph: SocialGraph, a: str, b: str,
                 population: Optional[int] = None) -> OverlapResult:
    """Hypergeometric test: do ``a`` and ``b`` share more friends than chance?

    If ``a`` has ``K`` friends and ``b`` has ``n`` friends drawn at random
    from ``N`` people, the number of shared friends follows the
    hypergeometric distribution. A small p-value means the two circles
    overlap more than random ones would - they really are one company.

    Parameters
    ----------
    graph : SocialGraph
        The graph.
    a, b : str
        Two users in the graph.
    population : int, optional
        ``N``, the number of people the friends are "drawn" from. By default
        all people in the graph.

    Returns
    -------
    OverlapResult
        Observed and expected number of shared friends and the p-value.

    Raises
    ------
    ValueError
        If ``population`` is smaller than the friend circles.

    Examples
    --------
    >>> from instagraph.datasets import sample_graph
    >>> result = overlap_test(sample_graph(), "anna", "max")
    >>> result.observed, round(result.expected, 1), result.significant()
    (14, 12.7, False)
    """
    _check_graph(graph)
    friends_a = set(graph.mutuals(a)) - {b}
    friends_b = set(graph.mutuals(b)) - {a}
    N = graph.G.number_of_nodes() - 2 if population is None else check_positive_int(population, "population")
    if N < max(len(friends_a), len(friends_b)):
        raise ValueError("population is smaller than a friend circle")
    k = len(friends_a & friends_b)
    distribution = hypergeom(N, len(friends_a), len(friends_b))
    return OverlapResult(observed=k, expected=float(distribution.mean()),
                         p_value=float(distribution.sf(k - 1)))


@usernames("user")
def follow_timeline(graph: SocialGraph, user: str, freq: str = "Y") -> pd.DataFrame:
    """New followers and new following of a loaded account over time.

    Parameters
    ----------
    graph : SocialGraph
        The graph.
    user : str
        A loaded account (the timestamps come from its export).
    freq : {"M", "Q", "Y"}, optional
        Group by month, quarter or year.

    Returns
    -------
    pandas.DataFrame
        Index: periods; columns ``followers`` and ``following`` with the
        number of follows that started in that period. Follows without a
        timestamp are left out.

    Raises
    ------
    ValueError
        If ``user`` is not a loaded account or ``freq`` is unknown.

    Examples
    --------
    >>> from instagraph.datasets import sample_graph
    >>> table = follow_timeline(sample_graph(), "anna")
    >>> list(table.columns), int(table["following"].sum())
    (['followers', 'following'], 96)
    """
    _check_graph(graph)
    check_choice(freq, FREQUENCIES, "freq")
    if user not in graph.exports:
        raise ValueError(f"'{user}' is not a loaded account; timestamps exist only for owners")
    export = graph.exports[user]

    def per_period(people: dict) -> pd.Series:
        """Count follow timestamps per period."""
        stamps = pd.Series([t for t in people.values() if t], dtype="int64")
        periods = pd.to_datetime(stamps, unit="s").dt.to_period(freq)
        return periods.value_counts()

    table = pd.DataFrame({"followers": per_period(export.followers),
                          "following": per_period(export.following)}).fillna(0).astype(int)
    if not len(table):
        return table
    full = pd.period_range(table.index.min(), table.index.max(), freq=freq)
    return table.reindex(full, fill_value=0).rename_axis(FREQUENCIES[freq])


def degree_stats(graph: SocialGraph) -> pd.DataFrame:
    """Descriptive statistics of in- and out-degree (people only, owners excluded).

    Parameters
    ----------
    graph : SocialGraph
        The graph.

    Returns
    -------
    pandas.DataFrame
        Rows ``in_degree`` / ``out_degree``; columns ``mean``, ``std``,
        ``median``, ``max`` and ``share_ge_2`` (share of people connected to
        two or more loaded accounts).

    Examples
    --------
    >>> from instagraph.datasets import demo_graph
    >>> degree_stats(demo_graph()).loc["in_degree", ["mean", "max"]].tolist()
    [1.125, 2.0]
    """
    _check_graph(graph)
    df = graph.to_dataframe()[["in_degree", "out_degree"]].to_numpy(dtype=float)
    if not len(df):
        raise ValueError("the graph has no people besides the owners")
    stats = {
        "mean": df.mean(axis=0),
        "std": df.std(axis=0, ddof=1) if len(df) > 1 else np.zeros(2),
        "median": np.median(df, axis=0),
        "max": df.max(axis=0),
        "share_ge_2": (df >= 2).mean(axis=0),
    }
    return pd.DataFrame(stats, index=["in_degree", "out_degree"]).round(3)
