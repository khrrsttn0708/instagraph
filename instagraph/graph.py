"""The social graph built from one or more Instagram exports."""
from __future__ import annotations

import warnings
from functools import reduce
from itertools import combinations
from typing import Dict, Iterator, List, Optional, Set, Tuple

import networkx as nx
import pandas as pd

from .loader import Export, IncompleteExportWarning, PathLike, load_export
from .report import PairReport, UserSummary
from .validation import check_bool, check_positive_int, normalize_username, usernames


class SocialGraph:
    """Directed follow graph of several Instagram accounts.

    An edge ``a -> b`` means "a follows b". Every loaded export adds the edges
    of its owner: ``follower -> owner`` and ``owner -> followed``. A follow
    between two loaded accounts is known if *either* export contains it.

    Attributes
    ----------
    G : networkx.DiGraph
        The follow graph.
    exports : dict of str to Export
        Loaded exports by owner, in loading order.

    Examples
    --------
    >>> from instagraph.loader import Export
    >>> g = SocialGraph()
    >>> _ = g.add(Export("anna", followers={"bob": 0}, following={"bob": 0, "star": 0}))
    >>> g
    SocialGraph(owners=['anna'], people=3, follows=3)
    >>> g.mutuals("anna")
    ['bob']
    """

    def __init__(self) -> None:
        """Create an empty graph."""
        self.G = nx.DiGraph()
        self.exports: Dict[str, Export] = {}

    # ------------------------------------------------------------ loading

    @property
    def owners(self) -> List[str]:
        """Usernames whose exports are loaded, in loading order.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().owners
        ['anna', 'max']
        """
        return list(self.exports)

    def add_export(self, *paths: PathLike, owner: Optional[str] = None) -> Export:
        """Load an export (``.zip``, folder or JSON files) and add it to the graph.

        Parameters
        ----------
        *paths : str or pathlib.Path
            The archive downloaded from Instagram, an unpacked folder or the
            ``followers_*.json`` and ``following.json`` files.
        owner : str, optional
            Username of the account; read from the archive name if omitted.

        Returns
        -------
        Export
            The loaded export.

        Raises
        ------
        ExportError
            If the files cannot be used (see :func:`~instagraph.load_export`).
        ValueError
            If an export of the same owner is already loaded.

        Warns
        -----
        IncompleteExportWarning
            If the export was made for a limited date range and misses
            older followers.

        Examples
        --------
        >>> from instagraph.datasets import sample_export_path
        >>> g = SocialGraph()
        >>> g.add_export(sample_export_path("anna"), owner="anna")
        Export(owner='anna', followers=81, following=96)
        """
        return self.add(load_export(*paths, owner=owner))

    def add(self, export: Export) -> Export:
        """Add an already loaded :class:`~instagraph.Export`.

        Parameters
        ----------
        export : Export
            Followers and following of one account.

        Returns
        -------
        Export
            The same export.

        Raises
        ------
        TypeError
            If ``export`` is not an :class:`~instagraph.Export`.
        ValueError
            If an export of the same owner is already loaded.

        Warns
        -----
        IncompleteExportWarning
            If the export misses older followers.

        Examples
        --------
        >>> from instagraph.loader import Export
        >>> g = SocialGraph()
        >>> g.add(Export("anna", followers={"bob": 0}))
        Export(owner='anna', followers=1, following=0)
        """
        if not isinstance(export, Export):
            raise TypeError(f"export must be an Export, not {type(export).__name__}")
        if export.owner in self.exports:
            raise ValueError(f"The export of '{export.owner}' is already loaded.")
        if export.looks_incomplete:
            warnings.warn(export.incomplete_message(), IncompleteExportWarning, stacklevel=3)
        self.exports[export.owner] = export
        self.G.add_node(export.owner)
        self.G.add_edges_from((user, export.owner) for user in export.followers)
        self.G.add_edges_from((export.owner, user) for user in export.following)
        return export

    @classmethod
    def from_exports(cls, *paths: PathLike) -> "SocialGraph":
        """Build a graph from several archives named the Instagram way.

        Parameters
        ----------
        *paths : str or pathlib.Path
            One archive per account, e.g. ``instagram-anna-2026-12-15-x.zip``.

        Returns
        -------
        SocialGraph
            The graph with all exports loaded.

        Raises
        ------
        ExportError
            If an owner cannot be read from a file name.

        Examples
        --------
        >>> g = SocialGraph.from_exports()          # no archives -> empty graph
        >>> g.owners
        []
        """
        graph = cls()
        for path in paths:
            graph.add_export(path)
        return graph

    def incomplete_exports(self) -> List[str]:
        """Owners whose followers list looks cut by a date range.

        Returns
        -------
        list of str
            Owners to ask for an export with the date range "All time".

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().incomplete_exports()
        []
        """
        return [owner for owner, export in self.exports.items() if export.looks_incomplete]

    def iter_pairs(self) -> Iterator[Tuple[str, str]]:
        """Generate every pair of loaded accounts.

        Yields
        ------
        tuple of (str, str)
            ``(a, b)`` in loading order, each pair once.

        Examples
        --------
        >>> from instagraph.datasets import sample_graph
        >>> list(sample_graph().iter_pairs())
        [('anna', 'max'), ('anna', 'kate'), ('max', 'kate')]
        """
        yield from combinations(self.owners, 2)

    # ------------------------------------------------------------ one account

    @usernames("a", "b")
    def follows(self, a: str, b: str) -> bool:
        """``True`` if ``a`` follows ``b`` as far as the loaded exports know.

        Parameters
        ----------
        a, b : str
            Usernames in the graph.

        Returns
        -------
        bool

        Raises
        ------
        UnknownUserError
            If a user is not in the graph.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> g = demo_graph()
        >>> g.follows("anna", "star"), g.follows("star", "anna")
        (True, False)
        """
        return self.G.has_edge(a, b)

    @usernames("a", "b")
    def is_mutual(self, a: str, b: str) -> bool:
        """``True`` if ``a`` and ``b`` follow each other.

        Parameters
        ----------
        a, b : str
            Usernames in the graph.

        Returns
        -------
        bool

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().is_mutual("anna", "max")
        True
        """
        return self.G.has_edge(a, b) and self.G.has_edge(b, a)

    @usernames("user")
    def followers(self, user: str) -> Set[str]:
        """People who follow ``user`` (within the loaded data).

        Parameters
        ----------
        user : str
            Username in the graph.

        Returns
        -------
        set of str

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> sorted(demo_graph().followers("max"))
        ['anna', 'bob', 'fred', 'gina', 'hugo']
        """
        return set(self.G.predecessors(user))

    @usernames("user")
    def following(self, user: str) -> Set[str]:
        """People ``user`` follows (within the loaded data).

        Parameters
        ----------
        user : str
            Username in the graph.

        Returns
        -------
        set of str

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> sorted(demo_graph().following("anna"))
        ['bob', 'carl', 'dina', 'max', 'star']
        """
        return set(self.G.successors(user))

    @usernames("user")
    def mutuals(self, user: str) -> List[str]:
        """Friends: people who follow ``user`` and whom ``user`` follows.

        Parameters
        ----------
        user : str
            Username in the graph.

        Returns
        -------
        list of str
            Sorted usernames.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().mutuals("max")
        ['anna', 'bob', 'fred', 'gina']
        """
        return sorted(self.followers(user) & self.following(user))

    @usernames("user")
    def fans(self, user: str) -> List[str]:
        """People who follow ``user`` but are not followed back.

        Parameters
        ----------
        user : str
            Username in the graph.

        Returns
        -------
        list of str
            Sorted usernames.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().fans("anna")
        ['eve']
        """
        return sorted(self.followers(user) - self.following(user))

    @usernames("user")
    def not_following_back(self, user: str) -> List[str]:
        """People ``user`` follows who don't follow ``user`` back.

        Parameters
        ----------
        user : str
            Username in the graph.

        Returns
        -------
        list of str
            Sorted usernames.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().not_following_back("max")
        ['carl', 'star']
        """
        return sorted(self.following(user) - self.followers(user))

    @usernames("user")
    def summary(self, user: str) -> UserSummary:
        """Main numbers about one account.

        Parameters
        ----------
        user : str
            Username in the graph (usually a loaded account).

        Returns
        -------
        UserSummary
            Followers, following, friends, fans, not following back.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> s = demo_graph().summary("anna")
        >>> s.followers, s.following, len(s.mutuals)
        (5, 5, 4)
        """
        export = self.exports.get(user)
        return UserSummary(
            user=user,
            followers=len(self.followers(user)),
            following=len(self.following(user)),
            mutuals=self.mutuals(user),
            fans=self.fans(user),
            not_following_back=self.not_following_back(user),
            incomplete=bool(export and export.looks_incomplete),
        )

    # ------------------------------------------------------------ several accounts

    @usernames("user", "via")
    def friends_through(self, user: str, via: str) -> List[str]:
        """People ``user`` can get to know through ``via``.

        They are friends of ``via`` (mutual follow) and ``user`` does not
        follow them yet.

        Parameters
        ----------
        user : str
            Who is looking for new people.
        via : str
            The friend whose friends are offered.

        Returns
        -------
        list of str
            Sorted usernames.

        Raises
        ------
        ValueError
            If ``user`` and ``via`` are the same person.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().friends_through("anna", via="max")
        ['fred', 'gina']
        """
        if user == via:
            raise ValueError("user and via must be different people")
        return [p for p in self.mutuals(via) if p != user and not self.G.has_edge(user, p)]

    def _common(self, people_of, users) -> List[str]:
        """Intersection of ``people_of(u)`` over all ``users``, without the users themselves."""
        if len(users) < 2:
            raise ValueError("give at least two users")
        users = [normalize_username(u, "user") for u in users]
        sets = map(lambda u: set(people_of(u)), users)
        return sorted(reduce(set.intersection, sets) - set(users))

    def shared_friends(self, *users: str) -> List[str]:
        """People who are friends (mutual follow) with every one of ``users``.

        Parameters
        ----------
        *users : str
            Two or more usernames in the graph.

        Returns
        -------
        list of str
            Sorted usernames.

        Raises
        ------
        ValueError
            If fewer than two users are given.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().shared_friends("anna", "max")
        ['bob']
        """
        return self._common(self.mutuals, users)

    def common_followers(self, *users: str) -> List[str]:
        """People who follow every one of ``users``.

        Parameters
        ----------
        *users : str
            Two or more usernames in the graph.

        Returns
        -------
        list of str
            Sorted usernames.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().common_followers("anna", "max")
        ['bob']
        """
        return self._common(self.followers, users)

    def common_following(self, *users: str) -> List[str]:
        """People whom every one of ``users`` follows.

        Parameters
        ----------
        *users : str
            Two or more usernames in the graph.

        Returns
        -------
        list of str
            Sorted usernames.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().common_following("anna", "max")
        ['bob', 'carl', 'star']
        """
        return self._common(self.following, users)

    #: Alias kept for backwards compatibility with instagraph 0.2.
    common_friends = shared_friends

    @usernames("a", "b")
    def compare(self, a: str, b: str) -> PairReport:
        """Everything about how ``a`` and ``b`` are connected.

        Parameters
        ----------
        a, b : str
            Two different usernames in the graph.

        Returns
        -------
        PairReport
            Relation, shared friends, who can meet whom, common followers
            and following.

        Raises
        ------
        ValueError
            If ``a`` and ``b`` are the same.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> report = demo_graph().compare("anna", "max")
        >>> report.mutual, report.b_via_a, report.a_via_b
        (True, ['dina'], ['fred', 'gina'])
        """
        if a == b:
            raise ValueError("compare two different users")
        return PairReport(
            a=a, b=b,
            a_follows_b=self.G.has_edge(a, b),
            b_follows_a=self.G.has_edge(b, a),
            shared_friends=self.shared_friends(a, b),
            b_via_a=self.friends_through(b, via=a),
            a_via_b=self.friends_through(a, via=b),
            common_followers=self.common_followers(a, b),
            common_following=self.common_following(a, b),
        )

    def report(self) -> str:
        """Text report about all loaded accounts and every pair of them.

        Returns
        -------
        str
            Plain text, ready to print.

        Raises
        ------
        ValueError
            If no export is loaded.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> print(demo_graph().report().splitlines()[0])
        @anna
        """
        if not self.exports:
            raise ValueError("load at least one export first")
        parts = [str(self.summary(owner)) for owner in self.owners]
        parts += [str(self.compare(a, b)) for a, b in self.iter_pairs()]
        return "\n\n".join(parts)

    # ------------------------------------------------------------ whole graph

    def mutual_graph(self) -> nx.Graph:
        """Undirected graph that keeps only mutual follows.

        Returns
        -------
        networkx.Graph
            Nodes: owners and their friends; edges: mutual follows.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> M = demo_graph().mutual_graph()
        >>> M.has_edge("anna", "bob"), M.has_edge("anna", "eve")
        (True, False)
        """
        M = nx.Graph()
        M.add_nodes_from(self.owners)
        M.add_edges_from((a, b) for a, b in self.G.edges if self.G.has_edge(b, a))
        return M

    def to_dataframe(self) -> pd.DataFrame:
        """Table of every person and their relation to each loaded account.

        Returns
        -------
        pandas.DataFrame
            Index ``username``. For every owner ``o``: ``follows_o``
            (the person follows ``o``), ``o_follows`` and ``friend_of_o``.
            Plus ``friends_with`` - with how many owners the person is
            friends - and the degrees ``in_degree`` / ``out_degree``.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> df = demo_graph().to_dataframe()
        >>> bool(df.loc["bob", "friend_of_anna"]), int(df.loc["bob", "friends_with"])
        (True, 2)
        """
        people = sorted(set(self.G) - set(self.exports))
        data = {}
        for owner in self.owners:
            data[f"follows_{owner}"] = [self.G.has_edge(p, owner) for p in people]
            data[f"{owner}_follows"] = [self.G.has_edge(owner, p) for p in people]
            data[f"friend_of_{owner}"] = [a and b for a, b in
                                          zip(data[f"follows_{owner}"], data[f"{owner}_follows"])]
        df = pd.DataFrame(data, index=pd.Index(people, name="username"))
        df["friends_with"] = df.filter(like="friend_of_").sum(axis=1).astype(int)
        df["in_degree"] = [self.G.in_degree(p) for p in people]
        df["out_degree"] = [self.G.out_degree(p) for p in people]
        return df

    def connectors(self, n: Optional[int] = 10) -> List[Tuple[str, int]]:
        """People who are friends with the most loaded accounts.

        Parameters
        ----------
        n : int or None, optional
            How many to return; ``None`` returns everyone.

        Returns
        -------
        list of (str, int)
            ``(username, number_of_accounts)`` pairs with at least two
            accounts, best first.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().connectors()
        [('bob', 2)]
        """
        check_positive_int(n, "n", allow_none=True)
        df = self.to_dataframe()
        best = df.loc[df["friends_with"] > 1, "friends_with"]
        best = best.sort_index().sort_values(ascending=False, kind="stable")
        pairs = [(user, int(k)) for user, k in best.items()]
        return pairs[:n] if n else pairs

    def top_degree_centrality(self, n: int = 5, include_owners: bool = False) -> List[Tuple[str, float]]:
        """Most connected people by degree centrality.

        Parameters
        ----------
        n : int, optional
            How many to return.
        include_owners : bool, optional
            Also rank the loaded accounts (they always win, so off by default).

        Returns
        -------
        list of (str, float)
            ``(username, centrality)``, best first.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().top_degree_centrality(1)[0][0]
        'bob'
        """
        return self._top(nx.degree_centrality(self.G), n, include_owners)

    def top_betweenness_centrality(self, n: int = 5,
                                   include_owners: bool = False) -> List[Tuple[str, float]]:
        """People who bridge groups in the mutual-follow graph.

        Parameters
        ----------
        n : int, optional
            How many to return.
        include_owners : bool, optional
            Also rank the loaded accounts.

        Returns
        -------
        list of (str, float)
            ``(username, betweenness)``, best first.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().top_betweenness_centrality(1, include_owners=True)
        [('anna', 0.6)]
        """
        return self._top(nx.betweenness_centrality(self.mutual_graph()), n, include_owners)

    def _top(self, values: dict, n: int, include_owners: bool) -> List[Tuple[str, float]]:
        """Sort centrality values and keep the best ``n``."""
        check_positive_int(n, "n")
        check_bool(include_owners, "include_owners")
        items = [(u, v) for u, v in values.items() if include_owners or u not in self.exports]
        return sorted(items, key=lambda x: (-x[1], x[0]))[:n]

    @usernames("a", "b")
    def shortest_path(self, a: str, b: str, mutual_only: bool = False) -> Optional[List[str]]:
        """Shortest chain of people from ``a`` to ``b``.

        Parameters
        ----------
        a, b : str
            Usernames in the graph.
        mutual_only : bool, optional
            Walk only along mutual follows.

        Returns
        -------
        list of str or None
            The chain including ``a`` and ``b``, or ``None`` if there is none.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().shortest_path("dina", "fred", mutual_only=True)
        ['dina', 'anna', 'max', 'fred']
        """
        check_bool(mutual_only, "mutual_only")
        graph = self.mutual_graph() if mutual_only else self.G.to_undirected()
        try:
            return nx.shortest_path(graph, a, b)
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None

    # ------------------------------------------------------------ plots

    def plot_user(self, user: str, **kwargs):
        """Rings around ``user``: friends, fans, not following back.

        See :func:`instagraph.plots.plot_user` for the parameters.

        Returns
        -------
        matplotlib.figure.Figure

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> fig = demo_graph().plot_user("anna")
        """
        from .plots import plot_user
        return plot_user(self, user, **kwargs)

    def plot_mutual_graph(self, **kwargs):
        """All loaded accounts together, mutual follows only.

        See :func:`instagraph.plots.plot_mutual_graph` for the parameters.

        Returns
        -------
        matplotlib.figure.Figure

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> fig = demo_graph().plot_mutual_graph(highlight=("max", "anna"))
        """
        from .plots import plot_mutual_graph
        return plot_mutual_graph(self, **kwargs)

    def plot_pair(self, a: str, b: str, **kwargs):
        """Infographic: shared friends and who can meet whom through whom.

        See :func:`instagraph.plots.plot_pair` for the parameters.

        Returns
        -------
        matplotlib.figure.Figure

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> fig = demo_graph().plot_pair("anna", "max")
        """
        from .plots import plot_pair
        return plot_pair(self, a, b, **kwargs)

    def plot_degree_histogram(self, **kwargs):
        """How many loaded accounts follow / are followed by a person.

        See :func:`instagraph.plots.plot_degree_histogram`.

        Returns
        -------
        matplotlib.figure.Figure

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> fig = demo_graph().plot_degree_histogram()
        """
        from .plots import plot_degree_histogram
        return plot_degree_histogram(self, **kwargs)

    def __repr__(self) -> str:
        """Short description: owners, people and follows."""
        return (f"SocialGraph(owners={self.owners}, people={self.G.number_of_nodes()}, "
                f"follows={self.G.number_of_edges()})")
