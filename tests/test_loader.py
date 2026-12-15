import json

import pytest

from instagraph import ExportError, load_export
from instagraph.loader import guess_owner, parse_record

from conftest import NEW, OLD, SAMPLE, followers_json, write_export, zip_folder


def test_loads_unpacked_folder(make_export):
    export = load_export(make_export("anna", ["bob", "carl"], ["bob", "star"]), owner="anna")
    assert set(export.followers) == {"bob", "carl"}
    assert set(export.following) == {"bob", "star"}
    assert export.owner == "anna"


def test_loads_zip_and_guesses_owner_from_its_name(tmp_path, make_export):
    folder = make_export("raw", ["bob"], ["carl"])
    archive = zip_folder(folder, tmp_path / "instagram-anna.k-2026-12-15-AbCd.zip")
    export = load_export(archive)
    assert export.owner == "anna.k"
    assert set(export.followers) == {"bob"}


def test_loads_json_files_directly(make_export):
    folder = make_export("anna", ["bob"], ["carl"]) / "connections" / "followers_and_following"
    export = load_export(folder / "followers_1.json", folder / "following.json", owner="anna")
    assert set(export.following) == {"carl"}


def test_merges_several_followers_files(make_export):
    folder = make_export("anna", ["bob"], ["carl"]) / "connections" / "followers_and_following"
    (folder / "followers_2.json").write_text(json.dumps(followers_json(["dina", "bob"])))
    assert set(load_export(folder, owner="anna").followers) == {"bob", "dina"}


def test_owner_is_required_when_it_cannot_be_guessed(make_export):
    with pytest.raises(ExportError, match="owner"):
        load_export(make_export("folder", ["bob"], ["carl"]))


def test_missing_files_give_a_clear_error(tmp_path):
    (tmp_path / "following.json").write_text('{"relationships_following": []}')
    with pytest.raises(ExportError, match="followers_1.json"):
        load_export(tmp_path, owner="anna")


def test_html_export_is_reported(tmp_path):
    (tmp_path / "followers_1.html").write_text("<html></html>")
    (tmp_path / "following.html").write_text("<html></html>")
    with pytest.raises(ExportError, match="JSON"):
        load_export(tmp_path, owner="anna")


def test_missing_path():
    with pytest.raises(ExportError, match="does not exist"):
        load_export("no/such/folder", owner="anna")


@pytest.mark.parametrize("record, expected", [
    ({"string_list_data": [{"value": "Bob", "timestamp": 5}]}, ("bob", 5)),
    ({"title": "carl", "string_list_data": [{"href": "x", "timestamp": 7}]}, ("carl", 7)),
    ({"title": "", "string_list_data": [{"href": "https://www.instagram.com/_u/dina/"}]}, ("dina", 0)),
    ({"title": " @Eve ", "string_list_data": []}, ("eve", 0)),
])
def test_parse_record_handles_all_known_layouts(record, expected):
    assert parse_record(record) == expected


def test_owner_is_not_their_own_follower(make_export):
    export = load_export(make_export("anna", ["anna", "bob"], ["anna"]), owner="@Anna")
    assert export.owner == "anna"
    assert "anna" not in export.followers and "anna" not in export.following


def test_incomplete_export_is_detected(make_export):
    last_year = load_export(make_export("a", ["bob"], ["carl"], followers_ts=NEW, following_ts=OLD),
                            owner="a")
    assert last_year.looks_incomplete
    assert "All time" in last_year.incomplete_message()
    full = load_export(make_export("b", ["bob"], ["carl"], followers_ts=OLD, following_ts=OLD), owner="b")
    assert not full.looks_incomplete


def test_guess_owner():
    assert guess_owner("instagram-khrystyna_00-2026-12-15-2JmN1NDo.zip") == "khrystyna_00"
    assert guess_owner("connections.zip") is None


def test_sample_data_loads():
    for name in ("anna", "max", "kate"):
        export = load_export(SAMPLE / name, owner=name)
        assert export.followers and export.following
        assert not export.looks_incomplete
    assert load_export(SAMPLE / "max_last_year", owner="max").looks_incomplete
