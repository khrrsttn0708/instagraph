"""Reading and writing Instagram "Followers and following" data exports.

Instagram lets you download your data from *Accounts Center -> Your
information and permissions -> Download your information*. The archive
contains ``connections/followers_and_following/`` with

* ``followers_1.json`` (``followers_2.json``, ... for big accounts) - who follows you;
* ``following.json`` - whom you follow.

:func:`load_export` accepts the downloaded ``.zip`` as is, an unpacked folder
(any level above ``followers_and_following`` works) or the JSON files themselves.
"""
from __future__ import annotations

import json
import re
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, Iterable, Iterator, Optional, Tuple, Union

from .validation import check_path, normalize_username

PathLike = Union[str, Path]

FOLLOWERS_FILE = re.compile(r"(^|/)followers_\d+\.json$", re.IGNORECASE)
FOLLOWING_FILE = re.compile(r"(^|/)following\.json$", re.IGNORECASE)
HTML_FILE = re.compile(r"(^|/)(followers_\d+|following)\.html$", re.IGNORECASE)
ZIP_OWNER = re.compile(r"instagram-([a-z0-9._]+?)-\d{4}-\d{2}-\d{2}", re.IGNORECASE)

#: If the oldest follower is this much newer than the oldest account you follow,
#: the export was most likely made for a limited date range ("Last year").
INCOMPLETE_GAP_DAYS = 180


class ExportError(ValueError):
    """The given path is not a usable Instagram followers/following export.

    Examples
    --------
    >>> try:
    ...     load_export("no/such/folder", owner="anna")
    ... except ExportError as error:
    ...     print(error)
    no/such/folder does not exist.
    """


class IncompleteExportWarning(UserWarning):
    """The export looks cut by a date range, so old followers are missing.

    Examples
    --------
    >>> import warnings
    >>> from instagraph import SocialGraph
    >>> old, new = 1_600_000_000, 1_780_000_000
    >>> export = Export("anna", followers={"bob": new}, following={"carl": old})
    >>> with warnings.catch_warnings(record=True) as caught:
    ...     warnings.simplefilter("always")
    ...     _ = SocialGraph().add(export)
    >>> caught[0].category.__name__
    'IncompleteExportWarning'
    """


@dataclass
class Export:
    """Followers and following of one Instagram account.

    Parameters
    ----------
    owner : str
        Username of the account the export belongs to.
    followers : dict of str to int
        Who follows ``owner``: username -> Unix time of the follow (0 if unknown).
    following : dict of str to int
        Whom ``owner`` follows: username -> Unix time of the follow.
    source : str, optional
        Where the export was loaded from.

    Raises
    ------
    TypeError
        If ``followers`` or ``following`` is not a dict of usernames to ints.
    ValueError
        If a username is not valid.

    Examples
    --------
    >>> export = Export("@Anna", followers={"bob": 0, "max": 0}, following={"bob": 0})
    >>> export
    Export(owner='anna', followers=2, following=1)
    >>> sorted(export.followers)
    ['bob', 'max']
    """

    owner: str
    followers: Dict[str, int] = field(default_factory=dict)
    following: Dict[str, int] = field(default_factory=dict)
    source: str = ""

    def __post_init__(self) -> None:
        """Validate and normalize the fields after creation."""
        self.owner = normalize_username(self.owner, "owner")
        self.followers = _clean_people(self.followers, "followers", self.owner)
        self.following = _clean_people(self.following, "following", self.owner)
        if not isinstance(self.source, str):
            raise TypeError("source must be a string")

    @property
    def first_follower_date(self) -> Optional[datetime]:
        """Date of the oldest follow in ``followers`` (UTC), ``None`` if unknown.

        Examples
        --------
        >>> Export("anna", followers={"bob": 1_600_000_000}).first_follower_date.year
        2020
        """
        return _oldest(self.followers.values())

    @property
    def first_following_date(self) -> Optional[datetime]:
        """Date of the oldest follow in ``following`` (UTC), ``None`` if unknown.

        Examples
        --------
        >>> Export("anna", following={"bob": 0}).first_following_date is None
        True
        """
        return _oldest(self.following.values())

    @property
    def looks_incomplete(self) -> bool:
        """``True`` if followers start much later than following.

        This is what an export with the date range "Last year" looks like:
        everyone who followed you before that year is simply not in the file,
        so they would wrongly appear as "not following back".

        Examples
        --------
        >>> old, new = 1_600_000_000, 1_780_000_000
        >>> Export("anna", followers={"bob": new}, following={"carl": old}).looks_incomplete
        True
        >>> Export("anna", followers={"bob": old}, following={"carl": old}).looks_incomplete
        False
        """
        first_follower, first_following = self.first_follower_date, self.first_following_date
        if first_follower is None or first_following is None:
            return False
        return (first_follower - first_following).days > INCOMPLETE_GAP_DAYS

    def incomplete_message(self) -> str:
        """Human-readable explanation of why the export looks incomplete.

        Returns
        -------
        str
            The message (also used for :class:`IncompleteExportWarning`).

        Raises
        ------
        ValueError
            If the export does not look incomplete.

        Examples
        --------
        >>> old, new = 1_600_000_000, 1_780_000_000
        >>> e = Export("anna", followers={"bob": new}, following={"carl": old})
        >>> "All time" in e.incomplete_message()
        True
        """
        if not self.looks_incomplete:
            raise ValueError(f"The export of '{self.owner}' looks complete.")
        return (
            f"The export of '{self.owner}' looks incomplete: it has only "
            f"{len(self.followers)} followers, all of them since "
            f"{self.first_follower_date:%Y-%m-%d}, while following goes back to "
            f"{self.first_following_date:%Y-%m-%d}. Download the data again with the "
            "date range 'All time' - otherwise older followers are counted as "
            "'not following back'."
        )

    def renamed(self, mapping: Callable[[str], str]) -> "Export":
        """Return a copy with every username (owner included) passed through ``mapping``.

        Parameters
        ----------
        mapping : callable
            Function ``old_username -> new_username``.

        Returns
        -------
        Export
            The renamed copy; timestamps are kept.

        Raises
        ------
        TypeError
            If ``mapping`` is not callable.

        Examples
        --------
        >>> Export("anna", followers={"bob": 0}).renamed(lambda u: u + "_x")
        Export(owner='anna_x', followers=1, following=0)
        """
        if not callable(mapping):
            raise TypeError("mapping must be callable")
        return Export(owner=mapping(self.owner),
                      followers={mapping(u): t for u, t in self.followers.items()},
                      following={mapping(u): t for u, t in self.following.items()},
                      source=self.source)

    def __repr__(self) -> str:
        """Short description: owner and the sizes of both lists."""
        return (f"Export(owner={self.owner!r}, followers={len(self.followers)}, "
                f"following={len(self.following)})")


def _clean_people(people, name: str, owner: str) -> Dict[str, int]:
    """Validate a username -> timestamp dict and drop the owner."""
    if not isinstance(people, dict):
        raise TypeError(f"{name} must be a dict of username -> timestamp")
    clean = {}
    for user, ts in people.items():
        if isinstance(ts, bool) or not isinstance(ts, int):
            raise TypeError(f"timestamp of {user!r} in {name} must be an int")
        user = normalize_username(user, f"username in {name}")
        if user != owner:
            clean.setdefault(user, ts)
    return clean


def _oldest(timestamps: Iterable[int]) -> Optional[datetime]:
    """Oldest non-zero timestamp as a UTC datetime."""
    values = [t for t in timestamps if t]
    return datetime.fromtimestamp(min(values), tz=timezone.utc) if values else None


# ---------------------------------------------------------------- JSON records

def parse_record(item: dict) -> Tuple[str, int]:
    """Return ``(username, timestamp)`` of one follower/following record.

    Instagram has used several layouts over the years: the username may be in
    ``string_list_data[0].value`` (older exports), in ``title`` (newer exports
    of following) or only in the profile link.

    Parameters
    ----------
    item : dict
        One element of ``followers_1.json`` or ``relationships_following``.

    Returns
    -------
    tuple of (str, int)
        Lower-case username (``""`` if there is none) and Unix time (0 if unknown).

    Raises
    ------
    TypeError
        If ``item`` is not a dict.

    Examples
    --------
    >>> parse_record({"string_list_data": [{"value": "Bob", "timestamp": 5}]})
    ('bob', 5)
    >>> parse_record({"title": "", "string_list_data": [{"href": "https://www.instagram.com/_u/dina/"}]})
    ('dina', 0)
    """
    if not isinstance(item, dict):
        raise TypeError(f"a record must be a dict, not {type(item).__name__}")
    data = (item.get("string_list_data") or [{}])[0]
    username = data.get("value") or item.get("title") or ""
    if not username and data.get("href"):
        username = data["href"].rstrip("/").split("/")[-1]
    return username.strip().lstrip("@").lower(), int(data.get("timestamp") or 0)


def iter_records(data, key: str) -> Iterator[Tuple[str, int]]:
    """Generate ``(username, timestamp)`` pairs from parsed JSON.

    Parameters
    ----------
    data : list or dict
        Parsed content of a followers/following file.
    key : str
        Key under which newer exports keep the list
        (``"relationships_followers"`` or ``"relationships_following"``).

    Yields
    ------
    tuple of (str, int)
        One pair per record that has a username.

    Raises
    ------
    TypeError
        If ``data`` is neither a list nor a dict.

    Examples
    --------
    >>> records = [{"string_list_data": [{"value": "bob", "timestamp": 1}]}, {"string_list_data": []}]
    >>> list(iter_records(records, "relationships_followers"))
    [('bob', 1)]
    """
    if isinstance(data, dict):
        data = data.get(key, [])
    if not isinstance(data, list):
        raise TypeError("export data must be a list or a dict")
    for item in data:
        username, timestamp = parse_record(item)
        if username:
            yield username, timestamp


def parse_followers(data) -> Dict[str, int]:
    """Usernames from the content of ``followers_N.json``.

    Parameters
    ----------
    data : list or dict
        Parsed JSON.

    Returns
    -------
    dict of str to int
        username -> timestamp, first occurrence wins.

    Examples
    --------
    >>> parse_followers([{"string_list_data": [{"value": "bob", "timestamp": 3}]}])
    {'bob': 3}
    """
    return _first_wins(iter_records(data, "relationships_followers"))


def parse_following(data) -> Dict[str, int]:
    """Usernames from the content of ``following.json``.

    Parameters
    ----------
    data : list or dict
        Parsed JSON.

    Returns
    -------
    dict of str to int
        username -> timestamp, first occurrence wins.

    Examples
    --------
    >>> parse_following({"relationships_following": [{"title": "max", "string_list_data": [{}]}]})
    {'max': 0}
    """
    return _first_wins(iter_records(data, "relationships_following"))


def _first_wins(pairs: Iterable[Tuple[str, int]]) -> Dict[str, int]:
    """Collect pairs into a dict keeping the first timestamp of every username."""
    result: Dict[str, int] = {}
    for username, timestamp in pairs:
        result.setdefault(username, timestamp)
    return result


# ---------------------------------------------------------------- files

def iter_files(path: Path) -> Iterator[Tuple[str, Callable[[], str]]]:
    """Generate ``(name, read_text)`` for every file of a zip, a folder or one file.

    The content is read lazily: ``read_text()`` is called only for the files
    that are needed.

    Parameters
    ----------
    path : pathlib.Path
        A ``.zip`` archive, a folder or a single file.

    Yields
    ------
    tuple of (str, callable)
        Relative name with ``/`` separators and a function returning the text.

    Raises
    ------
    FileNotFoundError
        If ``path`` does not exist.

    Examples
    --------
    >>> from instagraph.datasets import sample_dir
    >>> sorted(name for name, _ in iter_files(sample_dir() / "anna"))
    ['followers_1.json', 'following.json']
    """
    path = check_path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    if path.is_dir():
        for file in sorted(path.rglob("*")):
            if file.is_file():
                yield file.relative_to(path).as_posix(), lambda file=file: file.read_text(encoding="utf-8")
    elif zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as archive:
            for name in archive.namelist():
                yield name, lambda name=name: archive.read(name).decode("utf-8")
    else:
        yield path.name, lambda: path.read_text(encoding="utf-8")


def guess_owner(path: PathLike) -> Optional[str]:
    """Username from an archive name like ``instagram-anna-2026-12-15-xYz.zip``.

    Parameters
    ----------
    path : str or pathlib.Path
        Archive path.

    Returns
    -------
    str or None
        The username, or ``None`` if the name doesn't follow Instagram's pattern.

    Examples
    --------
    >>> guess_owner("Downloads/instagram-anna.k-2026-12-15-2JmN1NDo.zip")
    'anna.k'
    >>> guess_owner("connections.zip") is None
    True
    """
    match = ZIP_OWNER.search(check_path(path).name)
    return match.group(1).lower() if match else None


def load_export(*paths: PathLike, owner: Optional[str] = None) -> Export:
    """Load one account's export.

    Parameters
    ----------
    *paths : str or pathlib.Path
        The downloaded ``.zip``, an unpacked folder, or the
        ``followers_*.json`` and ``following.json`` files.
    owner : str, optional
        The account's username. Can be omitted for archives named the way
        Instagram names them (``instagram-<username>-<date>-....zip``).

    Returns
    -------
    Export
        Followers and following of the account.

    Raises
    ------
    ExportError
        If a path doesn't exist, the files are missing, the export is in HTML
        format or the owner is unknown.
    TypeError, ValueError
        If an argument has a wrong type or value.

    Examples
    --------
    >>> from instagraph.datasets import sample_dir
    >>> load_export(sample_dir() / "anna", owner="anna")
    Export(owner='anna', followers=81, following=96)
    """
    if not paths:
        raise ExportError("Give the path to an Instagram export.")
    paths = tuple(check_path(p) for p in paths)
    if owner is not None:
        owner = normalize_username(owner, "owner")
    followers: Dict[str, int] = {}
    following: Dict[str, int] = {}
    found_followers = found_following = found_html = False

    for path in paths:
        if not path.exists():
            raise ExportError(f"{path.as_posix()} does not exist.")
        owner = owner or guess_owner(path)
        for name, read in iter_files(path):
            if FOLLOWERS_FILE.search(name):
                for user, ts in parse_followers(_json(read, name)).items():
                    followers.setdefault(user, ts)
                found_followers = True
            elif FOLLOWING_FILE.search(name):
                for user, ts in parse_following(_json(read, name)).items():
                    following.setdefault(user, ts)
                found_following = True
            elif HTML_FILE.search(name):
                found_html = True

    source = ", ".join(p.as_posix() for p in paths)
    if not (found_followers and found_following):
        if found_html:
            raise ExportError(f"{source} is an HTML export. Download your data again "
                              "and choose the format JSON.")
        missing = "followers_1.json" if not found_followers else "following.json"
        raise ExportError(f"No {missing} in {source}. Use the Instagram export "
                          "'Followers and following' in JSON format.")
    if not owner:
        raise ExportError(f"Cannot tell whose export {source} is: pass owner='username'.")
    return Export(owner=owner, followers=followers, following=following, source=source)


def _json(read: Callable[[], str], name: str):
    """Parse JSON text, turning syntax errors into ExportError."""
    try:
        return json.loads(read())
    except json.JSONDecodeError as error:
        raise ExportError(f"{name} is not valid JSON: {error}") from error


def save_export(export: Export, folder: PathLike) -> Path:
    """Write an :class:`Export` in Instagram's own JSON layout.

    Useful to store an anonymized copy of real data
    (see :func:`instagraph.privacy.anonymize`).

    Parameters
    ----------
    export : Export
        The export to save.
    folder : str or pathlib.Path
        Destination folder; created if needed.

    Returns
    -------
    pathlib.Path
        The folder, which now contains ``followers_1.json`` and ``following.json``.

    Raises
    ------
    TypeError
        If ``export`` is not an :class:`Export`.

    Examples
    --------
    >>> import tempfile
    >>> folder = save_export(Export("anna", followers={"bob": 5}), tempfile.mkdtemp())
    >>> load_export(folder, owner="anna").followers
    {'bob': 5}
    """
    if not isinstance(export, Export):
        raise TypeError("export must be an Export")
    folder = check_path(folder, "folder")
    folder.mkdir(parents=True, exist_ok=True)
    followers = [{"title": "", "media_list_data": [], "string_list_data": [
        {"href": f"https://www.instagram.com/{u}", "value": u, "timestamp": t}]}
        for u, t in export.followers.items()]
    following = {"relationships_following": [{"title": u, "string_list_data": [
        {"href": f"https://www.instagram.com/_u/{u}", "timestamp": t}]}
        for u, t in export.following.items()]}
    (folder / "followers_1.json").write_text(json.dumps(followers, indent=2), encoding="utf-8")
    (folder / "following.json").write_text(json.dumps(following, indent=2), encoding="utf-8")
    return folder

