# instagraph — specification

Specification of the package, written by the team and given to the coding agent
(spec-driven development). The code in `instagraph/` was generated from this
document; `docs/PROMPTS.md` records the prompts and fixes.

## 1. Topic

**instagraph** — a Python package for social network analysis of Instagram
followers and following. It loads the official Instagram data exports of
several people, builds a directed follow graph and answers questions about
friends, shared friends and whom one person can get to know through another,
with statistics and visualizations.

Area: data analysis and processing, data visualization, statistical analysis,
discrete mathematics (graphs).

## 2. Problem

Instagram shows only small pieces of this information ("Followed by X and 73
others") and doesn't let you analyse your network or compare it with a friend's.
Its data export contains the full lists, but as raw JSON that is hard to read.
Exports downloaded for a limited date range ("Last year") silently miss older
followers, which leads to wrong conclusions such as "this person doesn't follow
me" when they do.

## 3. Tasks

1. Read Instagram "Followers and following" exports in every known layout
   (`.zip`, folder, JSON files; usernames in `value`, `title` or the link).
2. Detect incomplete exports and warn the user.
3. Build one graph from several exports; a follow between two loaded accounts is
   known if either export contains it.
4. For one account: friends (mutual follow), fans, not following back.
5. For two or more accounts: shared friends, common followers, common following,
   and **whom user A can get to know through user B** (B's friends whom A doesn't
   follow).
6. Graph measures: in-degree / out-degree and their histogram, degree centrality
   (most influential), betweenness centrality (bridges between groups), common
   acquaintances of two people, shortest path ("through how many people I know X").
7. Statistics: reciprocity, Jaccard similarity of circles, hypergeometric test
   of the overlap of two friend circles, follow timeline, degree statistics,
   a pandas table of all people.
8. Pictures (matplotlib): mutual and one-way follows in different colours, node size
   depends on the number of followers inside the graph; one account, two accounts,
   all accounts together with highlight, degree histogram, timeline, similarity heatmap.
9. Anonymize real exports so they can be shared.
10. Other users install the package from GitHub with `pip` and use it in Jupyter.

## 4. Users and use cases

| Who | Wants to | Uses |
|---|---|---|
| Two friends | see whom they can meet through each other | `SocialGraph.compare`, `plot_pair` |
| A student / analyst | study a small social network | `to_dataframe`, `stats`, centrality |
| A researcher sharing data | publish data without real usernames | `privacy.anonymize` |

## 5. Definitions

| Term | Definition |
|---|---|
| follows(a, b) | edge `a → b` in the graph |
| friends(u) | follows(u, p) and follows(p, u) |
| fans(u) | follows(p, u) and not follows(u, p) |
| not following back(u) | follows(u, p) and not follows(p, u) |
| shared friends(a, b, …) | intersection of friends of every user |
| common followers / following | intersection of followers / following |
| friends through(u, via) | friends(via) minus u minus everyone u follows |
| incomplete export | oldest follower is more than 180 days newer than the oldest following |

## 6. Requirements to the implementation

### 6.1 Modules (logical split)

| Module | Responsibility | Style |
|---|---|---|
| `validation` | input checks, `@usernames` decorator, `UnknownUserError` | functional, decorator |
| `loader` | `Export` dataclass, reading `.zip`/folders/JSON, `save_export` | generators (`iter_records`, `iter_files`) |
| `graph` | `SocialGraph` class: all analysis on a `networkx.DiGraph` | OOP + `functools.reduce`, `map` |
| `report` | frozen dataclasses `UserSummary`, `PairReport` | OOP |
| `stats` | reciprocity, similarity, overlap test, timeline, degree stats | numpy, pandas, scipy |
| `plots` | matplotlib figures | functions returning `Figure` |
| `privacy` | pseudonyms, `anonymize` | closures |
| `datasets` | sample data shipped with the package, `demo_graph` | |

### 6.2 Input validation

* Every public function and method checks its arguments and raises
  `TypeError` (wrong type), `ValueError` (wrong value), `UnknownUserError`
  (a `KeyError`: user not in the graph) or `ExportError` (unusable files).
* Usernames are normalized in one place (`normalize_username`: strip, remove `@`,
  lower-case, Instagram's character set, ≤ 30 characters); methods use the
  `@usernames(...)` decorator instead of repeating the checks.

### 6.3 Libraries

`networkx` (graph), `numpy`, `pandas`, `scipy` (`spatial.distance.pdist`,
`stats.hypergeom`), `matplotlib`. Standard library: `zipfile`, `json`,
`dataclasses`, `functools`, `itertools`, `argparse`, `hashlib`.

### 6.4 Pythonic style

* PEP 8 naming and layout, lines ≤ 110 characters, type hints on public APIs.
* f-strings, comprehensions, generators instead of building big lists when the
  data is streamed, `pathlib` for paths, `dataclasses` for records.
* Library code never prints and never calls `plt.show()`; plotting functions
  return the `Figure`.
* Warnings (`IncompleteExportWarning`) for problems that don't stop the work,
  exceptions for those that do.
* Absolute imports between packages, relative imports inside the package.

### 6.5 Documentation

* Every module has a docstring.
* Every public class, method and function has a full NumPy-style docstring:
  summary, Parameters, Returns/Yields, Raises (where relevant) and **Examples**.
  The examples are doctests and run in the test suite.
* Private helpers (`_name`) have a one-line summary docstring.
* `README.md`: a separate header in Ukrainian (subject, topic, author),
  then English: description, features, installation, usage, API, examples.
* Examples: `examples/real_data_example.ipynb` (**real, anonymized data**) and
  `examples/sample_data_example.ipynb` (sample data shipped with the package).

### 6.6 Tests

`pytest` tests for every module plus the doctests (`--doctest-modules`), a test
that checks the docstring rules of 6.5, and GitHub Actions CI on Python
3.10 / 3.12 / 3.13.

### 6.7 Packaging

`pyproject.toml` (setuptools), MIT `LICENSE`, sample data as package data,
console script `instagraph`, installable with
`pip install git+https://github.com/khrrsttn0708/instagraph.git`.

### 6.8 Privacy

Real exports are never committed (`.gitignore`: `data/`, `exports/`, `*.zip`).
Real data in the repository is anonymized with `privacy.anonymize`.

## 7. Architecture

```mermaid
classDiagram
    class Export {
        +str owner
        +dict followers
        +dict following
        +looks_incomplete bool
        +renamed(mapping) Export
    }
    class SocialGraph {
        +DiGraph G
        +dict exports
        +add_export(*paths, owner)
        +add(export)
        +mutuals(user) list
        +fans(user) list
        +not_following_back(user) list
        +friends_through(user, via) list
        +shared_friends(*users) list
        +compare(a, b) PairReport
        +summary(user) UserSummary
        +to_dataframe() DataFrame
        +mutual_graph() Graph
        +plot_*()
    }
    class UserSummary
    class PairReport
    SocialGraph "1" o-- "*" Export
    SocialGraph ..> UserSummary : creates
    SocialGraph ..> PairReport : creates
    loader ..> Export : creates
    stats ..> SocialGraph : uses
    plots ..> SocialGraph : uses
    privacy ..> Export : renames
```

Data flow: `.zip / folder` → `loader.load_export` → `Export` →
`SocialGraph.add` → `networkx.DiGraph` → analysis (`graph`, `stats`) →
results (`report` objects, `pandas.DataFrame`) → pictures (`plots`).

## 8. Acceptance criteria

* All tests and doctests pass.
* On the team's real exports the numbers match the Instagram app
  (common followers 70 vs 73 shown by the app).
* An incomplete export produces `IncompleteExportWarning`.
* The example notebook runs from top to bottom without errors.
