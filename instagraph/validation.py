"""Input checks used by every public function of the package.

The checks raise the built-in exceptions a Python user expects:
``TypeError`` for a value of the wrong type, ``ValueError`` for a value of
the right type but wrong content, and :class:`UnknownUserError` (a
``KeyError``) for a username that is not in the graph.
"""
from __future__ import annotations

import functools
import inspect
import os
import re
from pathlib import Path
from typing import Any, Callable, Iterable, Optional, Tuple, TypeVar

F = TypeVar("F", bound=Callable[..., Any])

#: Instagram usernames: letters, digits, periods and underscores, at most 30 characters.
USERNAME_PATTERN = re.compile(r"^[a-z0-9._]{1,30}$")


class UnknownUserError(KeyError):
    """The username is valid but is not part of the graph.

    Examples
    --------
    >>> from instagraph.datasets import demo_graph
    >>> try:
    ...     demo_graph().mutuals("nobody")
    ... except UnknownUserError as error:
    ...     print("not found")
    not found
    """


def normalize_username(value: Any, name: str = "username") -> str:
    """Return ``value`` as a clean Instagram username.

    Leading/trailing spaces and a leading ``@`` are removed and the result is
    lower-cased, because Instagram usernames are case-insensitive.

    Parameters
    ----------
    value : str
        The username to check, e.g. ``"@Anna.K"``.
    name : str, optional
        Argument name used in the error message.

    Returns
    -------
    str
        The normalized username.

    Raises
    ------
    TypeError
        If ``value`` is not a string.
    ValueError
        If ``value`` is empty or contains characters Instagram does not allow.

    Examples
    --------
    >>> normalize_username(" @Anna.K ")
    'anna.k'
    >>> normalize_username("bad name!")
    Traceback (most recent call last):
    ...
    ValueError: username 'bad name!' is not a valid Instagram username ...
    """
    if not isinstance(value, str):
        raise TypeError(f"{name} must be a string, not {type(value).__name__}")
    username = value.strip().lstrip("@").lower()
    if not USERNAME_PATTERN.fullmatch(username):
        raise ValueError(f"{name} {value!r} is not a valid Instagram username "
                         "(letters, digits, '.' and '_', 1-30 characters)")
    return username


def check_positive_int(value: Any, name: str = "n", allow_none: bool = False) -> Optional[int]:
    """Check that ``value`` is a positive integer (or ``None`` if allowed).

    Parameters
    ----------
    value : int or None
        The value to check.
    name : str, optional
        Argument name used in the error message.
    allow_none : bool, optional
        Accept ``None`` (meaning "no limit").

    Returns
    -------
    int or None
        ``value`` unchanged.

    Raises
    ------
    TypeError
        If ``value`` is not an ``int`` (``bool`` is rejected too).
    ValueError
        If ``value`` is smaller than 1.

    Examples
    --------
    >>> check_positive_int(5)
    5
    >>> check_positive_int(None, allow_none=True) is None
    True
    >>> check_positive_int(0)
    Traceback (most recent call last):
    ...
    ValueError: n must be at least 1, got 0
    """
    if value is None and allow_none:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an int, not {type(value).__name__}")
    if value < 1:
        raise ValueError(f"{name} must be at least 1, got {value}")
    return value


def check_bool(value: Any, name: str) -> bool:
    """Check that ``value`` is ``True`` or ``False``.

    Parameters
    ----------
    value : bool
        The value to check.
    name : str
        Argument name used in the error message.

    Returns
    -------
    bool
        ``value`` unchanged.

    Raises
    ------
    TypeError
        If ``value`` is not a ``bool``.

    Examples
    --------
    >>> check_bool(True, "labels")
    True
    >>> check_bool("yes", "labels")
    Traceback (most recent call last):
    ...
    TypeError: labels must be True or False, not str
    """
    if not isinstance(value, bool):
        raise TypeError(f"{name} must be True or False, not {type(value).__name__}")
    return value


def check_choice(value: Any, choices: Iterable[str], name: str) -> str:
    """Check that ``value`` is one of ``choices``.

    Parameters
    ----------
    value : str
        The value to check.
    choices : iterable of str
        Allowed values.
    name : str
        Argument name used in the error message.

    Returns
    -------
    str
        ``value`` unchanged.

    Raises
    ------
    ValueError
        If ``value`` is not one of ``choices``.

    Examples
    --------
    >>> check_choice("M", ("M", "Q", "Y"), "freq")
    'M'
    >>> check_choice("W", ("M", "Q", "Y"), "freq")
    Traceback (most recent call last):
    ...
    ValueError: freq must be one of ['M', 'Q', 'Y'], got 'W'
    """
    choices = list(choices)
    if value not in choices:
        raise ValueError(f"{name} must be one of {choices}, got {value!r}")
    return value


def check_size(value: Any, name: str = "figsize") -> Tuple[float, float]:
    """Check a matplotlib figure size ``(width, height)`` in inches.

    Parameters
    ----------
    value : tuple of two numbers
        Width and height, both positive.
    name : str, optional
        Argument name used in the error message.

    Returns
    -------
    tuple of float
        The size as floats.

    Raises
    ------
    TypeError
        If ``value`` is not a pair of numbers.
    ValueError
        If a number is not positive.

    Examples
    --------
    >>> check_size((8, 6))
    (8.0, 6.0)
    >>> check_size((8, -1))
    Traceback (most recent call last):
    ...
    ValueError: figsize values must be positive, got (8, -1)
    """
    if (not isinstance(value, (tuple, list)) or len(value) != 2
            or not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in value)):
        raise TypeError(f"{name} must be a pair of numbers (width, height), got {value!r}")
    if min(value) <= 0:
        raise ValueError(f"{name} values must be positive, got {tuple(value)}")
    return float(value[0]), float(value[1])


def check_path(value: Any, name: str = "path") -> Path:
    """Check that ``value`` is a path (``str`` or ``os.PathLike``).

    Parameters
    ----------
    value : str or os.PathLike
        The path to check. It does not have to exist.
    name : str, optional
        Argument name used in the error message.

    Returns
    -------
    pathlib.Path
        The path as a :class:`~pathlib.Path`.

    Raises
    ------
    TypeError
        If ``value`` is not a string or path-like object.
    ValueError
        If ``value`` is an empty string.

    Examples
    --------
    >>> check_path("exports/anna").name
    'anna'
    >>> check_path(42)
    Traceback (most recent call last):
    ...
    TypeError: path must be a str or os.PathLike, not int
    """
    if not isinstance(value, (str, os.PathLike)):
        raise TypeError(f"{name} must be a str or os.PathLike, not {type(value).__name__}")
    if isinstance(value, str) and not value.strip():
        raise ValueError(f"{name} must not be empty")
    return Path(value)


def usernames(*arg_names: str) -> Callable[[F], F]:
    """Decorator: validate and normalize username arguments of a method.

    Every argument listed in ``arg_names`` is passed through
    :func:`normalize_username`. If the decorated function is a method of an
    object with a ``G`` graph (like :class:`~instagraph.SocialGraph`), the
    user must also be a node of that graph, otherwise
    :class:`UnknownUserError` is raised.

    Parameters
    ----------
    *arg_names : str
        Names of the arguments that hold usernames.

    Returns
    -------
    callable
        The decorator.

    Examples
    --------
    >>> @usernames("user")
    ... def hello(user):
    ...     return "hi " + user
    >>> hello("@Anna")
    'hi anna'
    >>> hello(7)
    Traceback (most recent call last):
    ...
    TypeError: user must be a string, not int
    """
    def decorator(func: F) -> F:
        """Wrap ``func`` with the username checks."""
        signature = inspect.signature(func)
        missing = [n for n in arg_names if n not in signature.parameters]
        if missing:
            raise TypeError(f"{func.__name__}() has no arguments {missing}")

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            """Check the username arguments, then call ``func``."""
            bound = signature.bind(*args, **kwargs)
            graph = bound.arguments.get("self")
            for arg in arg_names:
                if arg not in bound.arguments:
                    continue
                user = normalize_username(bound.arguments[arg], arg)
                if graph is not None and hasattr(graph, "G") and user not in graph.G:
                    raise UnknownUserError(
                        f"'{user}' is not in the graph. Loaded accounts: {list(graph.exports)}")
                bound.arguments[arg] = user
            return func(*bound.args, **bound.kwargs)

        return wrapper  # type: ignore[return-value]

    return decorator
