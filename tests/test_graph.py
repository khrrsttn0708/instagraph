import pytest

from instagraph import IncompleteExportWarning, SocialGraph

from conftest import NEW, OLD, SAMPLE


def test_one_account(two_friends):
    g = two_friends
    assert g.mutuals("anna") == ["bob", "carl", "dina", "max"]
    assert g.fans("anna") == ["eve"]
    assert g.not_following_back("anna") == ["star"]


def test_follow_between_loaded_accounts_is_taken_from_both_files(make_export):
    # max's followers file is cut and misses anna, but anna's following has max
    g = SocialGraph()
    g.add_export(make_export("anna", ["max"], ["max"]), owner="anna")
    g.add_export(make_export("max", [], ["anna"]), owner="max")
    assert g.is_mutual("anna", "max")
    assert "anna" in g.mutuals("max")


def test_friends_through(two_friends):
    g = two_friends
    # max's friends: bob, fred, gina, anna. anna already follows bob, is anna herself.
    assert g.friends_through("anna", via="max") == ["fred", "gina"]
    # anna's friends: bob, carl, dina, max. max follows bob and carl (carl is not mutual, but
    # max already follows him), max is max himself.
    assert g.friends_through("max", via="anna") == ["dina"]


def test_common_people(two_friends):
    g = two_friends
    assert g.shared_friends("anna", "max") == ["bob"]
    assert g.common_friends("anna", "max") == ["bob"]          # old name still works
    assert g.common_followers("anna", "max") == ["bob"]
    assert g.common_following("anna", "max") == ["bob", "carl", "star"]


def test_compare(two_friends):
    report = two_friends.compare("anna", "@MAX")
    assert report.mutual
    assert report.shared_friends == ["bob"]
    assert report.b_via_a == ["dina"]
    assert report.a_via_b == ["fred", "gina"]
    text = str(report)
    assert "@anna <-> @max: follow each other" in text
    assert report.to_dict()["mutual"] is True


def test_one_sided_relation(make_export):
    g = SocialGraph()
    g.add_export(make_export("a", [], ["b"]), owner="a")
    g.add_export(make_export("b", ["a"], []), owner="b")
    report = g.compare("a", "b")
    assert report.a_follows_b and not report.b_follows_a
    assert "only @a follows @b" in str(report)


def test_summary_and_report(two_friends):
    summary = two_friends.summary("anna")
    assert (summary.followers, summary.following) == (5, 5)
    assert len(summary.mutuals) == 4
    text = two_friends.report()
    assert "@anna" in text and "@max <-> " not in text and "@anna <-> @max" in text


def test_unknown_user_and_duplicates(two_friends, make_export):
    with pytest.raises(KeyError, match="nobody"):
        two_friends.mutuals("nobody")
    with pytest.raises(ValueError, match="already loaded"):
        two_friends.add_export(make_export("again", ["x"], ["y"]), owner="anna")


def test_incomplete_export_warns(make_export):
    g = SocialGraph()
    with pytest.warns(IncompleteExportWarning, match="All time"):
        g.add_export(make_export("a", ["x"], ["y"], followers_ts=NEW, following_ts=OLD), owner="a")
    assert g.incomplete_exports() == ["a"]
    assert g.summary("a").incomplete


def test_mutual_graph_and_connectors(two_friends):
    M = two_friends.mutual_graph()
    assert M.has_edge("anna", "bob") and M.has_edge("anna", "max")
    assert not M.has_edge("anna", "eve")
    assert two_friends.connectors() == [("bob", 2)]


def test_paths_and_centrality(two_friends):
    g = two_friends
    assert g.shortest_path("dina", "fred", mutual_only=True) == ["dina", "anna", "max", "fred"]
    assert g.shortest_path("eve", "hugo", mutual_only=True) is None
    top = g.top_degree_centrality(3)
    assert all(user not in g.owners for user, _ in top)
    assert g.top_betweenness_centrality(1, include_owners=True)[0][0] in g.owners


def test_from_exports_with_sample_data():
    g = SocialGraph()
    for name in ("anna", "max", "kate"):
        g.add_export(SAMPLE / name, owner=name)
    assert g.owners == ["anna", "max", "kate"]
    assert g.is_mutual("anna", "max")
    assert g.follows("max", "kate") and not g.follows("kate", "max")
    report = g.compare("anna", "max")
    # definitions hold on real-sized data
    assert set(report.b_via_a) <= set(g.mutuals("anna"))
    assert not set(report.b_via_a) & g.following("max")
    assert "SocialGraph(owners=['anna', 'max', 'kate']" in repr(g)
