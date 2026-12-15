"""Anonymizing real exports before sharing them.

Usernames are replaced by stable pseudonyms (``user_3f9a1c2b``): the same
person gets the same pseudonym in every export anonymized with the same
``salt``, so the graph structure - who follows whom, shared friends - is kept,
while nobody can be recognized.
"""
from __future__ import annotations

import hashlib
from typing import Callable, Iterable

from .loader import Export
from .validation import normalize_username


def pseudonymizer(salt: str, keep: Iterable[str] = ()) -> Callable[[str], str]:
    """Build a function that maps a username to its pseudonym.

    Parameters
    ----------
    salt : str
        Secret text mixed into the hash. Without it a pseudonym cannot be
        traced back by hashing candidate usernames. Keep it private.
    keep : iterable of str, optional
        Usernames that stay as they are (e.g. the owners who agreed to be named).

    Returns
    -------
    callable
        ``username -> pseudonym``, the same input always gives the same output.

    Raises
    ------
    TypeError
        If ``salt`` is not a string.
    ValueError
        If ``salt`` is empty.

    Examples
    --------
    >>> hide = pseudonymizer("secret", keep=["anna"])
    >>> hide("anna"), hide("bob") == hide("bob"), hide("bob").startswith("user_")
    ('anna', True, True)
    """
    if not isinstance(salt, str):
        raise TypeError("salt must be a string")
    if not salt:
        raise ValueError("salt must not be empty")
    kept = {normalize_username(u, "keep") for u in keep}

    def hide(username: str) -> str:
        """Return the pseudonym of a username (kept names unchanged)."""
        if username in kept:
            return username
        digest = hashlib.sha256(f"{salt}:{username}".encode("utf-8")).hexdigest()
        return f"user_{digest[:8]}"

    return hide


def anonymize(*exports: Export, salt: str, keep: Iterable[str] = ()) -> list:
    """Anonymize one or more exports consistently.

    Parameters
    ----------
    *exports : Export
        Exports to anonymize together (use the same call, or the same salt,
        for exports you want to analyse together).
    salt : str
        Secret text for the pseudonyms (see :func:`pseudonymizer`).
    keep : iterable of str, optional
        Usernames to keep.

    Returns
    -------
    list of Export
        Anonymized copies in the same order; timestamps are kept.

    Raises
    ------
    TypeError
        If an item is not an :class:`~instagraph.Export`.
    ValueError
        If no export is given.

    Examples
    --------
    >>> a = Export("anna", followers={"bob": 0}, following={"bob": 0})
    >>> m = Export("max", followers={"bob": 0}, following={"bob": 0})
    >>> a2, m2 = anonymize(a, m, salt="s3cret", keep=["anna", "max"])
    >>> list(a2.followers) == list(m2.followers) and "bob" not in a2.followers
    True
    """
    if not exports:
        raise ValueError("give at least one export")
    bad = [type(e).__name__ for e in exports if not isinstance(e, Export)]
    if bad:
        raise TypeError(f"expected Export objects, got {bad}")
    hide = pseudonymizer(salt, keep)
    return [export.renamed(hide) for export in exports]
