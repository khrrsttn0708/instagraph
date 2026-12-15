"""Rebuild the README pictures (docs/img) and the executed example notebooks.

    python scripts/build_docs.py
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import nbformat  # noqa: E402
from nbconvert.preprocessors import ExecutePreprocessor  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from instagraph.datasets import sample_graph  # noqa: E402

IMG = ROOT / "docs" / "img"
EXAMPLES = ROOT / "examples"
md = nbformat.v4.new_markdown_cell
code = nbformat.v4.new_code_cell


def figures():
    """Pictures used in README.md."""
    IMG.mkdir(parents=True, exist_ok=True)
    g = sample_graph()
    pictures = {
        "user.png": g.plot_user("anna"),
        "pair.png": g.plot_pair("anna", "max"),
        "together.png": g.plot_mutual_graph(),
        "through.png": g.plot_mutual_graph(highlight=("max", "anna")),
    }
    for name, fig in pictures.items():
        fig.savefig(IMG / name, dpi=110, bbox_inches="tight", facecolor="white")
        plt.close(fig)


GUIDE = {
    "timeline": "**How to read:** one pair of bars per year. The coloured bar is how many people started "
                "following the account that year, the grey bar is how many people the account started "
                "following. Older followers are only there if the export was made for *All time*.",
    "user": "**How to read:** the big circle in the centre is the account. **Green** dots (inner ring) are "
            "friends: mutual follow. **Orange** dots (middle ring) follow the account, but the account "
            "doesn't follow them (one-way). **Grey** dots (outer ring) are followed by the account, but don't "
            "follow back (one-way). The numbers in the legend are the sizes of the groups.",
    "pair": "**How to read:** the circles are the friends (mutual follows) of the two accounts. Left number: "
            "friends of only the first account, middle (purple): **shared friends**, right: friends of only "
            "the second account. The cards below: how many people each account can get to know through the "
            "other (the other's friends whom it doesn't follow yet). The line under the title: whether they "
            "follow each other and how many followers / following they have in common.",
    "together": "**How to read:** only mutual follows are drawn. The big circles are the loaded accounts, the "
                "thick grey line between them means they are friends. Dots in an account's colour are friends "
                "of only that account; **purple** dots in the middle are **shared friends**. A dot is bigger "
                "when more of the loaded accounts follow that person.",
    "highlight": "**How to read:** the same picture, but only the people the first account can meet through "
                 "the second one keep their colour; everybody else (including shared friends and the "
                 "people the first account already follows) is faded grey.",
    "degrees": "**How to read:** left — for how many people (bar height) the number of loaded accounts that "
               "follow them is 0, 1, 2… (in-degree); right — the same for how many loaded accounts they "
               "follow (out-degree). Tall bars at 1 mean that most people are connected to one account only; "
               "the bar at the maximum shows people connected to all accounts.",
    "similarity": "**How to read:** each cell is the Jaccard similarity of two accounts: the share of people "
                  "that the two circles have in common, from 0 (nothing in common) to 1 (the same people). "
                  "The diagonal is always 1. Darker = more similar.",
}

REAL_NOTEBOOK = [
    md("# instagraph on real data\n\n"
       "Two real Instagram accounts of the project team, **@khrrysttyna** and **@olliss_k**, "
       "exported from Instagram on 2026-12-15 (*Followers and following*, JSON, date range **All time**).\n\n"
       "**Privacy.** The usernames of all other people were replaced by pseudonyms with "
       "`instagraph.anonymize` before the data was added to the repository. The same person has the "
       "same pseudonym in both exports, so the structure of the network is unchanged:\n\n"
       "```python\n"
       "from instagraph import load_export, anonymize, save_export\n"
       "k = load_export(\"instagram-khrrysttyna-2026-12-15-....zip\")\n"
       "o = load_export(\"connections-2.zip\", owner=\"olliss_k\")\n"
       "for e in anonymize(k, o, salt=SECRET, keep=[\"khrrysttyna\", \"olliss_k\"]):\n"
       "    save_export(e, f\"real_data/{e.owner}\")\n"
       "```"),
    md("## 1. Load the data"),
    code("import warnings\n"
         "from instagraph import SocialGraph\n"
         "from instagraph import stats\n"
         "from instagraph.plots import plot_similarity, plot_timeline\n\n"
         "g = SocialGraph()\n"
         "with warnings.catch_warnings(record=True) as caught:\n"
         "    warnings.simplefilter(\"always\")\n"
         "    g.add_export(\"real_data/khrrysttyna\", owner=\"khrrysttyna\")\n"
         "    g.add_export(\"real_data/olliss_k\", owner=\"olliss_k\")\n"
         "for w in caught:\n"
         "    print(\"WARNING:\", w.message, \"\\n\")\n"
         "g"),
    md("## 2. Data check\n\n"
       "An export made with a limited date range (*Last year*) misses older followers. "
       "`incomplete_exports()` lists such exports; both of ours were made with **All time**, so the list "
       "is empty, and the follower timeline starts in 2018–2020 together with the following timeline."),
    code("g.incomplete_exports()"),
    code("stats.follow_timeline(g, \"khrrysttyna\")"),
    md(GUIDE["timeline"]),
    code("plot_timeline(g, \"khrrysttyna\");"),
    code("plot_timeline(g, \"olliss_k\");"),
    md("## 3. Each account"),
    code("print(g.summary(\"khrrysttyna\"))\nprint()\nprint(g.summary(\"olliss_k\"))"),
    md("The list of people who don't follow back:"),
    code("not_back = g.not_following_back(\"olliss_k\")\nlen(not_back), not_back[:5]"),
    md(GUIDE["user"]),
    code("g.plot_user(\"khrrysttyna\");"),
    code("g.plot_user(\"olliss_k\");"),
    md("## 4. The two accounts together"),
    code("print(g.compare(\"khrrysttyna\", \"olliss_k\"))"),
    md(GUIDE["pair"]),
    code("g.plot_pair(\"khrrysttyna\", \"olliss_k\");"),
    md(GUIDE["together"]),
    code("g.plot_mutual_graph();"),
    md(GUIDE["highlight"]),
    code("g.plot_mutual_graph(highlight=(\"olliss_k\", \"khrrysttyna\"));"),
    code("g.plot_mutual_graph(highlight=(\"khrrysttyna\", \"olliss_k\"));"),
    md("## 5. Graph analysis\n\n"
       "In-degree = how many people in the graph follow a person, out-degree = how many they follow. "
       "In the pictures of friends the node size grows with the in-degree."),
    md(GUIDE["degrees"]),
    code("g.plot_degree_histogram();"),
    md("**Degree centrality** — who is connected to the most people; **betweenness centrality** — who "
       "lies on the most shortest paths, i.e. who is a *bridge* between groups."),
    code("g.top_degree_centrality(5, include_owners=True)"),
    code("g.top_betweenness_centrality(5, include_owners=True)"),
    md("**Common acquaintances** of the two accounts and the **shortest path** — through how many "
       "people one person is connected to another."),
    code("shared = g.shared_friends(\"khrrysttyna\", \"olliss_k\")\nlen(shared), shared[:5]"),
    code("someone = g.friends_through(\"khrrysttyna\", via=\"olliss_k\")[0]\n"
         "print(\" -> \".join(g.shortest_path(\"khrrysttyna\", someone)))"),
    md("## 6. Statistics"),
    code("{user: round(stats.reciprocity(g, user), 3) for user in g.owners}"),
    code("import pandas as pd\n\n"
         "pd.Series({circle: stats.similarity_matrix(g, circle).iat[0, 1]\n"
         "           for circle in (\"following\", \"followers\", \"mutuals\")}, name=\"Jaccard\").round(3)"),
    md(GUIDE["similarity"]),
    code("plot_similarity(g, \"following\");"),
    code("result = stats.overlap_test(g, \"khrrysttyna\", \"olliss_k\")\n"
         "result, result.significant()"),
    code("stats.degree_stats(g)"),
    code("df = g.to_dataframe()\n"
         "df.groupby(\"friends_with\").size().rename(\"people\")"),
    md("## 7. Conclusions\n\n"
       "* The accounts follow each other and have **60 shared friends**. By chance one would expect "
       "about 36: the hypergeometric test gives p ≈ 2·10⁻⁶, so the two friend circles really overlap "
       "— they are one company, not two random circles.\n"
       "* **@olliss_k can get to know 189 people through @khrrysttyna**, and @khrrysttyna can meet 82 "
       "through @olliss_k: @khrrysttyna has more friends (253 against 147) and is the main bridge.\n"
       "* **70 common followers** — Instagram shows 73; the small difference is accounts that Instagram "
       "does not put in the export (for example deactivated ones) or follows that changed between the "
       "check and the export.\n"
       "* The accounts behave differently: @olliss_k follows few people (187) and returns 79 % of "
       "these follows, but 399 of her 546 followers are not followed back; @khrrysttyna follows and is "
       "followed by about 380 people and returns 65 % of follows.\n"
       "* Betweenness centrality is 0.83 for @khrrysttyna and 0.46 for @olliss_k: most shortest paths "
       "in the network go through @khrrysttyna, she is the main bridge; any friend of one account is "
       "at most two steps from the other."),
]


SAMPLE_NOTEBOOK = [
    md("# instagraph on the built-in sample data\n\n"
       "A second example on a different dataset: generated exports of three people — **anna**, **max** "
       "and **kate** (not real accounts). They are shipped with the package, so this notebook runs right "
       "after `pip install`."),
    code("from instagraph import SocialGraph\n"
         "from instagraph.datasets import sample_export_path\n\n"
         "g = SocialGraph()\n"
         "for name in [\"anna\", \"max\", \"kate\"]:\n"
         "    g.add_export(sample_export_path(name), owner=name)\n"
         "g"),
    md("## 1. One account"),
    code("print(g.summary(\"anna\"))"),
    code("g.not_following_back(\"anna\")[:10]"),
    md(GUIDE["user"]),
    code("g.plot_user(\"anna\");"),
    md("## 2. Two accounts"),
    code("print(g.compare(\"anna\", \"kate\"))"),
    md(GUIDE["pair"]),
    code("g.plot_pair(\"anna\", \"kate\");"),
    md("## 3. Three accounts together\n\n" + GUIDE["together"]),
    code("g.plot_mutual_graph();"),
    md(GUIDE["highlight"]),
    code("g.plot_mutual_graph(highlight=(\"kate\", \"max\"));"),
    md("## 4. Graph analysis"),
    md(GUIDE["degrees"]),
    code("g.plot_degree_histogram();"),
    code("g.top_degree_centrality(5)"),
    code("g.top_betweenness_centrality(5)"),
    md("Common acquaintances of all three accounts and the shortest path between two of them "
       "through mutual follows:"),
    code("g.shared_friends(\"anna\", \"max\", \"kate\")"),
    code("print(\" -> \".join(g.shortest_path(\"kate\", \"max\", mutual_only=True)))"),
    md(GUIDE["similarity"]),
    code("from instagraph.plots import plot_similarity\n"
         "plot_similarity(g, \"mutuals\");"),
]


def notebook(cells, path: Path):
    """Write the cells as a notebook and execute it in its folder."""
    nb = nbformat.v4.new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    ExecutePreprocessor(timeout=600, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(path.parent)}})
    nbformat.write(nb, path)


if __name__ == "__main__":
    figures()
    notebook(REAL_NOTEBOOK, EXAMPLES / "real_data_example.ipynb")
    notebook(SAMPLE_NOTEBOOK, EXAMPLES / "sample_data_example.ipynb")
    print("docs/img and examples/*.ipynb rebuilt")
