import json
import zipfile
from pathlib import Path

import matplotlib
import pytest

matplotlib.use("Agg")

SAMPLE = Path(__file__).resolve().parent.parent / "instagraph" / "data" / "sample"
OLD = 1_600_000_000   # 2020-09
NEW = 1_780_000_000   # 2026-05


def followers_json(users, ts=OLD):
    """followers_1.json in the layout Instagram uses (username in "value")."""
    return [{"title": "", "media_list_data": [], "string_list_data": [
        {"href": f"https://www.instagram.com/{u}", "value": u, "timestamp": ts}]} for u in users]


def following_json(users, ts=OLD):
    """following.json in the newer layout (username in "title")."""
    return {"relationships_following": [{"title": u, "string_list_data": [
        {"href": f"https://www.instagram.com/_u/{u}", "timestamp": ts}]} for u in users]}


def write_export(folder: Path, followers, following, followers_ts=OLD, following_ts=OLD) -> Path:
    folder = Path(folder) / "connections" / "followers_and_following"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "followers_1.json").write_text(json.dumps(followers_json(followers, followers_ts)))
    (folder / "following.json").write_text(json.dumps(following_json(following, following_ts)))
    return folder.parent.parent


def zip_folder(folder: Path, zip_path: Path) -> Path:
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for file in Path(folder).rglob("*"):
            if file.is_file():
                archive.write(file, file.relative_to(folder).as_posix())
    return zip_path


@pytest.fixture
def make_export(tmp_path):
    """make_export("anna", followers=[...], following=[...]) -> folder path."""
    def make(name, followers, following, **kwargs):
        return write_export(tmp_path / name, followers, following, **kwargs)
    return make


@pytest.fixture
def two_friends(make_export):
    """A small world with a known answer.

    anna: friends bob, carl, dina, max | fan: eve | doesn't follow back: star
    max:  friends bob, fred, gina, anna | fan: hugo | doesn't follow back: star, carl
    """
    from instagraph import SocialGraph
    g = SocialGraph()
    g.add_export(make_export("anna", ["bob", "carl", "dina", "eve", "max"],
                             ["bob", "carl", "dina", "star", "max"]), owner="anna")
    g.add_export(make_export("max", ["bob", "fred", "gina", "hugo", "anna"],
                             ["bob", "fred", "gina", "star", "carl", "anna"]), owner="max")
    return g
