<div align="center">

**Спеціальні мови програмування**

**Розрахункова робота**

**Тема:** «instagraph — Python-пакет для аналізу соціальних зв'язків Instagram
(підписники та підписки) і їх візуалізації»

**Виконали:** Христина Галагдіна, Ольга Камінська, група СА-21

</div>

---

# instagraph

[![tests](https://github.com/khrrsttn0708/instagraph/actions/workflows/tests.yml/badge.svg)](https://github.com/khrrsttn0708/instagraph/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

**Social network analysis of Instagram followers and following.**
Load your Instagram data export and your friend's, and find out:

- who your **friends** are (mutual follow), your **fans** and who **doesn't follow you back**;
- your **shared friends**, common followers and common following;
- **whom you can get to know through your friend**: their friends whom you don't follow yet;
- whether your friend circles overlap more than chance (hypergeometric test), how similar they
  are (Jaccard), how reciprocal your follows are and how your network grew over time;
- who connects your groups, plus the shortest chain of people between two users;
- and get clear pictures of all of it.

<p align="center">
  <img src="docs/img/pair.png" width="640" alt="Two friends: shared friends and whom each can meet through the other">
</p>

| One account | Everyone together (mutual follows only) |
|:---:|:---:|
| <img src="docs/img/user.png" width="400"> | <img src="docs/img/together.png" width="460"> |

**Contents:** [Get your data](#1-get-your-data-from-instagram) ·
[Install](#2-install) · [Usage](#3-usage) · [Examples](#4-examples) · [Reading the pictures](#how-to-read-the-pictures) ·
[Definitions](#definitions) · [API](#api) · [Project structure](#project-structure) ·
[Development](#development) · [Use and improvements](#how-people-use-it) · [Specification](SPEC.md) · [Prompt history](docs/PROMPTS.md)

---

## 1. Get your data from Instagram

1. Instagram → **Settings** → **Accounts Center** → **Your information and permissions** → **Download your information**.
2. Choose **Some of your information** → **Followers and following**.
3. Format **JSON**, date range **All time**.
4. When the email arrives, download the `.zip`. **No need to unpack it.**

> [!IMPORTANT]
> Choose **All time** for the date range. With "Last year", Instagram's file leaves out everyone who followed you
> before that year. They would then show up as "not following back", and the numbers won't match the app.
> instagraph notices such exports and warns you (`IncompleteExportWarning`).

Ask your friend to do the same and send you their `.zip`.

## 2. Install

```bash
pip install git+https://github.com/khrrsttn0708/instagraph.git
```

Python 3.10+. Dependencies: `networkx`, `numpy`, `pandas`, `scipy`, `matplotlib`.

### How installation works

1. `pip` downloads the repository and reads [`pyproject.toml`](pyproject.toml): package name, version,
   required Python version and the list of dependencies.
2. It installs the dependencies (`networkx`, `numpy`, `pandas`, `scipy`, `matplotlib`) if they are missing.
3. It builds the package with `setuptools` and copies the folder `instagraph/` (the code and the sample data
   in `instagraph/data/`) into `site-packages` of the current Python environment.
4. From now on `import instagraph` works in any script or notebook of this environment.

It is a good idea to install it into a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows;  macOS / Linux: source .venv/bin/activate
pip install git+https://github.com/khrrsttn0708/instagraph.git
```

In Jupyter you can install it right from a cell: `%pip install git+https://github.com/khrrsttn0708/instagraph.git`.
For development: `git clone ...` and `pip install -e ".[dev]"` — the package is linked, not copied, so
changes in the code are visible at once.

### Imports

When you write `import instagraph`, Python runs `instagraph/__init__.py`. It imports the main objects from
the modules, so the short form works:

```python
from instagraph import SocialGraph, load_export, anonymize    # main API (listed in __all__)
from instagraph import stats                                  # module with statistics
from instagraph.plots import plot_similarity, plot_timeline   # functions not exported at the top level
from instagraph.datasets import sample_graph                  # sample data to try the package
```

| Import | What you get |
|---|---|
| `from instagraph import ...` | `SocialGraph`, `Export`, `load_export`, `save_export`, `anonymize`, `UserSummary`, `PairReport`, `ExportError`, `IncompleteExportWarning`, `UnknownUserError`, `__version__` |
| `instagraph.stats` | `reciprocity`, `similarity_matrix`, `overlap_test`, `follow_timeline`, `degree_stats` |
| `instagraph.plots` | all picture functions (the main ones are also `SocialGraph.plot_user`, `plot_pair`, `plot_mutual_graph`, `plot_degree_histogram`) |
| `instagraph.loader`, `instagraph.validation`, `instagraph.privacy`, `instagraph.datasets` | lower-level functions |

Inside the package the modules import each other with **relative** imports (`from .graph import SocialGraph`),
user code uses **absolute** imports (`from instagraph import SocialGraph`).

## 3. Usage

### In Python / Jupyter

```python
from instagraph import SocialGraph

g = SocialGraph()
g.add_export("instagram-anna-2026-12-15-AbCdEf.zip")   # username is read from the file name
g.add_export("exports/max", owner="max")                # or an unpacked folder + owner

print(g.compare("anna", "max"))
g.plot_pair("anna", "max")
g.plot_mutual_graph(highlight=("max", "anna"))          # whom max can meet through anna
```

```text
@anna <-> @max: follow each other
  shared friends             14   mutual with both
  @max can meet via @anna    56   _artem_, _orysia_, _zlata_, alina.art, alina62, ... (+48)
  @anna can meet via @max    31   _diana_, alina__38, artem, artem72, bohdan.art, ... (+23)
  common followers           14   follow both
  common following           18   both follow them
```

Statistics and tables:

```python
from instagraph import stats

g.to_dataframe()                                  # pandas table: every person x every account
stats.reciprocity(g, "anna")                      # share of anna's follows that are returned
stats.similarity_matrix(g, "mutuals")             # Jaccard similarity of friend circles
stats.overlap_test(g, "anna", "max")              # are there more shared friends than chance?
stats.follow_timeline(g, "anna", freq="Y")        # new followers / following per year
```

Try it without any data of your own — the package ships fake sample exports:

```python
from instagraph.datasets import sample_graph
g = sample_graph()          # anna, max and kate
```

### Sharing real data safely

```python
from instagraph import load_export, anonymize, save_export

mine = load_export("instagram-anna-2026-12-15-AbCdEf.zip")
friend = load_export("connections.zip", owner="max")
for export in anonymize(mine, friend, salt="a secret phrase", keep=["anna", "max"]):
    save_export(export, f"anonymized/{export.owner}")
```

Everybody except the kept owners gets a pseudonym (`user_3f9a1c2b`); the network structure is unchanged.

## 4. Examples

| Notebook | Data |
|---|---|
| [`examples/real_data_example.ipynb`](examples/real_data_example.ipynb) | **real exports** of the team's two accounts (other people anonymized) |
| [`examples/sample_data_example.ipynb`](examples/sample_data_example.ipynb) | generated exports of three people (anna, max, kate) shipped with the package |

Every public function and class also has runnable examples in its docstring, e.g. `help(SocialGraph.compare)`.

## How to read the pictures

| Picture | How to read it |
|---|---|
| `plot_user(user)` | The big circle is the account. **Green** dots (inner ring): friends, mutual follow. **Orange** (middle ring): they follow the account, it doesn't follow them. **Grey** (outer ring): the account follows them, they don't follow back. The legend gives the size of each group. |
| `plot_pair(a, b)` | Two circles of friends (mutual follows). Left number: friends of only `a`; middle, **purple**: shared friends; right: friends of only `b`. Cards: how many people each can get to know through the other. The line under the title: do they follow each other, common followers / following. |
| `plot_mutual_graph()` | Only mutual follows. Big circles: the loaded accounts; a thick grey line between two of them: they are friends. Dots in an account's colour: friends of only that account; **purple** dots: shared friends. A dot is bigger when more loaded accounts follow that person. |
| `plot_mutual_graph(highlight=(user, via))` | Same picture, but only the people `user` can meet through `via` are coloured (in `via`'s colour); everybody else, including shared friends and people `user` already follows, is grey. |
| `plot_degree_histogram()` | Left: how many people (bar height) are followed by 0, 1, 2… of the loaded accounts (in-degree). Right: how many people follow 0, 1, 2… of them (out-degree). A tall bar at 1: most people are connected to one account only. |
| `plot_timeline(graph, user)` | One pair of bars per year: coloured — new followers that year, grey — new following. |
| `plot_similarity(graph, circle)` | Jaccard similarity of every pair of accounts: the share of people their circles have in common, from 0 (nothing) to 1 (the same people). The diagonal is always 1; darker = more similar. |

## Definitions

| Term | Meaning | Method |
|---|---|---|
| friends | follow each other | `mutuals(user)` |
| fans | follow `user`, not followed back | `fans(user)` |
| not following back | `user` follows them, they don't follow back | `not_following_back(user)` |
| shared friends | friends of all given users | `shared_friends(a, b, ...)` |
| can meet through | friends of `via` whom `user` doesn't follow yet | `friends_through(user, via)` |
| common followers | follow all given users | `common_followers(a, b, ...)` |
| common following | all given users follow them | `common_following(a, b, ...)` |

If one export says that its owner follows the other loaded account, that follow is counted even if the other
export misses it.

## API

### `instagraph.SocialGraph`

| Method | Description |
|---|---|
| `add_export(*paths, owner=None)` | add a `.zip`, a folder or the JSON files of one account |
| `add(export)` | add an `Export` object |
| `followers(user)`, `following(user)` | sets of people |
| `mutuals(user)`, `fans(user)`, `not_following_back(user)` | sorted lists |
| `follows(a, b)`, `is_mutual(a, b)` | booleans |
| `friends_through(user, via)` | whom `user` can meet through `via` |
| `shared_friends(*users)`, `common_followers(*users)`, `common_following(*users)` | intersections |
| `summary(user)` → `UserSummary` | followers, following, friends, fans, not following back |
| `compare(a, b)` → `PairReport` | everything about two accounts (also `.to_dict()`) |
| `report()` | text report about all accounts and pairs |
| `to_dataframe()` | pandas table of every person and their relation to each account |
| `mutual_graph()` | undirected `networkx.Graph` of mutual follows |
| `connectors(n)` | people who are friends with the most loaded accounts |
| `top_degree_centrality(n)`, `top_betweenness_centrality(n)` | most connected people / bridges |
| `shortest_path(a, b, mutual_only=False)` | chain of people from `a` to `b` |
| `incomplete_exports()`, `iter_pairs()` | owners with incomplete exports; all pairs of owners |
| `plot_user`, `plot_pair`, `plot_mutual_graph`, `plot_degree_histogram` | pictures (return a `Figure`) |

### Modules

| Module | Main objects |
|---|---|
| `instagraph.loader` | `Export`, `load_export`, `save_export`, `iter_records`, `iter_files`, `ExportError`, `IncompleteExportWarning` |
| `instagraph.stats` | `reciprocity`, `similarity_matrix`, `overlap_test`, `follow_timeline`, `degree_stats` |
| `instagraph.plots` | `plot_user`, `plot_pair`, `plot_mutual_graph`, `plot_degree_histogram`, `plot_timeline`, `plot_similarity` |
| `instagraph.privacy` | `anonymize`, `pseudonymizer` |
| `instagraph.datasets` | `sample_graph`, `demo_graph`, `sample_export_path` |
| `instagraph.validation` | `normalize_username`, `usernames` decorator, `UnknownUserError`, other checks |

All functions check their input and raise `TypeError`, `ValueError`, `UnknownUserError` or `ExportError`
with a clear message.

## Project structure

```text
instagraph/
├── instagraph/              the package
│   ├── __init__.py          public API
│   ├── validation.py        input checks, @usernames decorator
│   ├── loader.py            Export, reading/writing exports (generators)
│   ├── graph.py             SocialGraph - the analysis
│   ├── report.py            UserSummary, PairReport
│   ├── stats.py             numpy / pandas / scipy statistics
│   ├── plots.py             matplotlib pictures
│   ├── privacy.py           anonymization
│   ├── datasets.py          built-in sample data
│   └── data/sample/         fake exports of anna, max, kate
├── tests/                   pytest tests (+ doctests of the package)
├── examples/                notebooks: real data (real_data/ = anonymized exports) and sample data
├── docs/                    img/ = pictures for this README, PROMPTS.md
├── scripts/                 sample-data and docs generators
├── SPEC.md                  specification
├── pyproject.toml
└── LICENSE
```

## Privacy

Your exports contain the usernames of real people. **Don't commit them to a public repository.** `.gitignore`
already excludes `data/`, `exports/` and `*.zip`. The real data in `examples/real_data/` is anonymized.

## Development

```bash
git clone https://github.com/khrrsttn0708/instagraph.git
cd instagraph
pip install -e ".[dev]"
pytest                          # tests + doctests
python scripts/build_docs.py    # rebuild README pictures and the example notebook
```

## How people use it

* **Two friends** compare their accounts: shared friends, common followers and whom each of them can get
  to know through the other.
* **One person** checks their own account: who doesn't follow back, who are the fans.
* **Students** use it as a small real network to learn graph measures (degrees, centrality, paths) and
  statistics on data they understand.

## Other applications

* A group of friends or a class: load several exports and find the people who connect the groups
  (betweenness centrality).
* A small business or a blogger: see which followers are shared with a partner account before a
  collaboration.
* Research and teaching: anonymized exports can be shared and analysed without real usernames.
* The same approach works for any "who follows whom" data (other social networks, citations).

## Possible improvements

* Interactive pictures (zoom, hover) and a simple web interface for people who don't use Python.
* Communities (clusters of friends) with community-detection algorithms from `networkx`.
* Recommendations: rank the people you can get to know by how many friends you share with them.
* Changes over time: compare two exports of the same account made on different dates.
* Publishing on PyPI, so that `pip install instagraph` works without the GitHub link.

## License

[MIT](LICENSE)
