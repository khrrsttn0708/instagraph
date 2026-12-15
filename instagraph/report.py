"""Plain result objects returned by :class:`instagraph.SocialGraph`."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import List


def _preview(people: List[str], n: int = 8) -> str:
    """First ``n`` usernames joined by commas."""
    if not people:
        return "-"
    text = ", ".join(people[:n])
    return text + (f", ... (+{len(people) - n})" if len(people) > n else "")


@dataclass(frozen=True)
class UserSummary:
    """Numbers about one account.

    Attributes
    ----------
    user : str
        The account.
    followers, following : int
        Sizes of the lists.
    mutuals : list of str
        Friends (mutual follow).
    fans : list of str
        Follow ``user``, not followed back.
    not_following_back : list of str
        ``user`` follows them, they don't follow back.
    incomplete : bool
        The export misses older followers.

    Examples
    --------
    >>> from instagraph.datasets import demo_graph
    >>> print(demo_graph().summary("anna"))
    @anna
      followers            5
      following            5
      friends (mutual)     4
      fans                 1   follow @anna, not followed back
      not following back   1
    """

    user: str
    followers: int
    following: int
    mutuals: List[str] = field(default_factory=list)
    fans: List[str] = field(default_factory=list)
    not_following_back: List[str] = field(default_factory=list)
    incomplete: bool = False

    def to_dict(self) -> dict:
        """The summary as a plain dict (e.g. for JSON or pandas).

        Returns
        -------
        dict

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().summary("anna").to_dict()["fans"]
        ['eve']
        """
        return asdict(self)

    def __str__(self) -> str:
        """Readable multi-line summary of one account."""
        lines = [
            f"@{self.user}",
            f"  followers            {self.followers}",
            f"  following            {self.following}",
            f"  friends (mutual)     {len(self.mutuals)}",
            f"  fans                 {len(self.fans)}   follow @{self.user}, not followed back",
            f"  not following back   {len(self.not_following_back)}",
        ]
        if self.incomplete:
            lines.append("  ! followers list is incomplete - export again with 'All time'")
        return "\n".join(lines)


@dataclass(frozen=True)
class PairReport:
    """How two accounts are connected.

    Attributes
    ----------
    a, b : str
        The two accounts.
    a_follows_b, b_follows_a : bool
        Follows between them.
    shared_friends : list of str
        Mutual follow with both ``a`` and ``b``.
    b_via_a : list of str
        Friends of ``a`` whom ``b`` doesn't follow yet: whom ``b`` can get to
        know through ``a``.
    a_via_b : list of str
        The same the other way round.
    common_followers : list of str
        Follow both ``a`` and ``b``.
    common_following : list of str
        Both ``a`` and ``b`` follow them.

    Examples
    --------
    >>> from instagraph.datasets import demo_graph
    >>> print(demo_graph().compare("anna", "max"))
    @anna <-> @max: follow each other
      shared friends            1   mutual with both
      @max can meet via @anna   1   dina
      @anna can meet via @max   2   fred, gina
      common followers          1   follow both
      common following          3   both follow them
    """

    a: str
    b: str
    a_follows_b: bool
    b_follows_a: bool
    shared_friends: List[str] = field(default_factory=list)
    b_via_a: List[str] = field(default_factory=list)
    a_via_b: List[str] = field(default_factory=list)
    common_followers: List[str] = field(default_factory=list)
    common_following: List[str] = field(default_factory=list)

    @property
    def mutual(self) -> bool:
        """``True`` if ``a`` and ``b`` follow each other.

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().compare("anna", "max").mutual
        True
        """
        return self.a_follows_b and self.b_follows_a

    def to_dict(self) -> dict:
        """The report as a plain dict, including ``mutual``.

        Returns
        -------
        dict

        Examples
        --------
        >>> from instagraph.datasets import demo_graph
        >>> demo_graph().compare("anna", "max").to_dict()["a_via_b"]
        ['fred', 'gina']
        """
        data = asdict(self)
        data["mutual"] = self.mutual
        return data

    def __str__(self) -> str:
        """Readable multi-line report about two accounts."""
        a, b = self.a, self.b
        if self.mutual:
            relation = "follow each other"
        elif self.a_follows_b:
            relation = f"only @{a} follows @{b}"
        elif self.b_follows_a:
            relation = f"only @{b} follows @{a}"
        else:
            relation = "do not follow each other"
        rows = [
            ("shared friends", self.shared_friends, "mutual with both"),
            (f"@{b} can meet via @{a}", self.b_via_a, _preview(self.b_via_a)),
            (f"@{a} can meet via @{b}", self.a_via_b, _preview(self.a_via_b)),
            ("common followers", self.common_followers, "follow both"),
            ("common following", self.common_following, "both follow them"),
        ]
        width = max(len(label) for label, _, _ in rows)
        lines = [f"@{a} <-> @{b}: {relation}"]
        lines += [f"  {label:<{width}}  {len(people):>4}   {note}" for label, people, note in rows]
        return "\n".join(lines)
