import pandas as pd
import pytest

from instagraph import Export, SocialGraph, UnknownUserError, anonymize, load_export, save_export
from instagraph.datasets import demo_graph, sample_graph
from instagraph.privacy import pseudonymizer
from instagraph.stats import (degree_stats, follow_timeline, overlap_test, reciprocity,
                              similarity_matrix)
from instagraph.validation import (check_bool, check_choice, check_path, check_positive_int,
                                   check_size, normalize_username, usernames)


# ---------------------------------------------------------------- validation

@pytest.mark.parametrize("value, error", [
    (None, TypeError), (5, TypeError), ("", ValueError), ("two words", ValueError),
    ("a" * 31, ValueError), ("кирилиця", ValueError),
])
def test_normalize_username_rejects_bad_values(value, error):
    with pytest.raises(error):
        normalize_username(value)


def test_small_checks():
    assert check_positive_int(3) == 3
    with pytest.raises(TypeError):
        check_positive_int(True)
    with pytest.raises(TypeError):
        check_bool(1, "x")
    with pytest.raises(ValueError):
        check_choice("x", ["a"], "name")
    with pytest.raises(TypeError):
        check_size("big")
    with pytest.raises(ValueError):
        check_path("   ")


def test_usernames_decorator_checks_graph_membership():
    g = demo_graph()
    with pytest.raises(UnknownUserError):
        g.followers("nobody")
    with pytest.raises(TypeError):
        g.followers(None)
    assert g.follows("@ANNA", "Bob")
    with pytest.raises(TypeError, match="no arguments"):
        usernames("missing")(lambda user: user)


@pytest.mark.parametrize("call, error", [
    (lambda g: g.add("anna"), TypeError),
    (lambda g: g.friends_through("anna", "anna"), ValueError),
    (lambda g: g.compare("anna", "anna"), ValueError),
    (lambda g: g.shared_friends("anna"), ValueError),
    (lambda g: g.connectors(0), ValueError),
    (lambda g: g.top_degree_centrality("5"), TypeError),
    (lambda g: g.shortest_path("anna", "max", mutual_only="yes"), TypeError),
    (lambda g: g.plot_user("anna", show=("everything",)), ValueError),
    (lambda g: g.plot_user("anna", show="mutuals"), ValueError),
    (lambda g: g.plot_mutual_graph(highlight=("anna",)), ValueError),
    (lambda g: g.plot_pair("anna", "max", figsize=(0, 1)), ValueError),
])
def test_methods_validate_their_input(call, error):
    with pytest.raises(error):
        call(demo_graph())


def test_export_validation():
    with pytest.raises(TypeError):
        Export("anna", followers=["bob"])
    with pytest.raises(TypeError):
        Export("anna", followers={"bob": "yesterday"})
    with pytest.raises(ValueError):
        Export("anna", followers={"not valid!": 0})
    assert "anna" not in Export("anna", followers={"anna": 0, "bob": 0}).followers


def test_report_needs_exports():
    with pytest.raises(ValueError):
        SocialGraph().report()


def test_shared_friends_of_three_users():
    g = sample_graph()
    three = set(g.shared_friends("anna", "max", "kate"))
    assert three <= set(g.shared_friends("anna", "max"))
    assert three <= set(g.shared_friends("anna", "kate"))


# ---------------------------------------------------------------- stats

def test_reciprocity():
    g = demo_graph()
    assert reciprocity(g, "anna") == pytest.approx(0.8)
    assert 0 < reciprocity(g) < 1
    with pytest.raises(TypeError):
        reciprocity("graph")


def test_similarity_matrix():
    table = similarity_matrix(sample_graph(), "mutuals")
    assert list(table.index) == ["anna", "max", "kate"]
    assert (table.to_numpy().diagonal() == 1).all()
    assert table.equals(table.T)
    with pytest.raises(ValueError):
        similarity_matrix(sample_graph(), "likes")
    one = SocialGraph()
    one.add(Export("anna", followers={"bob": 0}))
    with pytest.raises(ValueError):
        similarity_matrix(one)


def test_overlap_test_detects_a_real_company():
    g = SocialGraph()
    friends = {f"f{i}": 0 for i in range(10)}
    g.add(Export("a", followers=friends, following=friends))
    g.add(Export("b", followers=friends, following=friends))
    for i in range(200):                       # lots of strangers in the graph
        g.G.add_edge(f"x{i}", "a")
    result = overlap_test(g, "a", "b")
    assert result.observed == 10 and result.significant()
    with pytest.raises(ValueError):
        overlap_test(g, "a", "b", population=3)
    with pytest.raises(ValueError):
        result.significant(alpha=2)


def test_follow_timeline():
    g = sample_graph()
    yearly = follow_timeline(g, "anna", "Y")
    monthly = follow_timeline(g, "anna", "M")
    assert isinstance(yearly, pd.DataFrame)
    assert yearly["followers"].sum() == monthly["followers"].sum() == 81
    with pytest.raises(ValueError):
        follow_timeline(g, "anna", "W")
    with pytest.raises(ValueError):
        follow_timeline(demo_graph(), "bob")          # not a loaded account


def test_degree_stats():
    table = degree_stats(sample_graph())
    assert list(table.index) == ["in_degree", "out_degree"]
    assert (table["max"] <= 3).all()


def test_to_dataframe():
    df = sample_graph().to_dataframe()
    assert {"friend_of_anna", "max_follows", "friends_with"} <= set(df.columns)
    assert df.index.name == "username"


# ---------------------------------------------------------------- privacy

def test_anonymize_keeps_structure(tmp_path):
    g = sample_graph()
    a, m = anonymize(g.exports["anna"], g.exports["max"], salt="test", keep=["anna", "max"])
    assert a.owner == "anna" and set(a.followers) & set(g.exports["anna"].followers) == {"max"}
    hidden = SocialGraph()
    hidden.add(load_export(save_export(a, tmp_path / "a"), owner="anna"))
    hidden.add(m)
    assert len(hidden.shared_friends("anna", "max")) == len(g.shared_friends("anna", "max"))
    assert len(hidden.friends_through("max", "anna")) == len(g.friends_through("max", "anna"))


def test_anonymize_errors():
    with pytest.raises(ValueError):
        anonymize(salt="x")
    with pytest.raises(TypeError):
        anonymize("anna", salt="x")
    with pytest.raises(ValueError):
        pseudonymizer("")
    assert pseudonymizer("a")("bob") != pseudonymizer("b")("bob")
