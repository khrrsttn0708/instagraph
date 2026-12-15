# Prompt history

The package was developed spec-first ([SPEC.md](../SPEC.md)) with the help of a coding agent
(Claude Code). The team (Khrystyna Halahdina, Olha Kaminska) wrote the prompts together, checked
every result and decided what to keep.

Each prompt is written as a task: goal, input, requirements and acceptance criteria.

---

## Stage 1 — Idea and design

### Prompt 1. Topic and approach

**Goal.** Choose the architecture of a course project for "Special programming languages": an
analytical Python package about social connections.
**Input.** Instagram data exports (followers and following).
**Requirements.** The program loads the files of one or more people and shows their connections
as graphs. It must be a reusable Python library, not a single script.
**Expected answer.** How the task can be solved, what can be added, how to implement it.

### Prompt 2. Feature list and constraints

**Requirements — basic:**
1. mutual and one-way follows in different colours;
2. a list of people who don't follow back;
3. node size depends on the number of followers inside the graph.

**Requirements — analysis:**
4. in-degree / out-degree of every node and a histogram of their distribution;
5. degree centrality (most influential) and betweenness centrality (bridges between groups);
6. common acquaintances of two chosen people;
7. shortest path: through how many people one person knows another.

**Requirements — delivery:** the project is published on GitHub; other users must be able to
install and use it; everything in English; examples in Jupyter notebooks; level of a second-year
student; nothing beyond the listed features.
**Decisions.** Static pictures with matplotlib. An interactive HTML graph (pyvis) and seaborn were
considered and later dropped to keep one plotting library.

---

## Stage 2 — Analysis of two accounts

### Prompt 3. Correct numbers and clear pictures

**Problem.** For a person who follows the account in Instagram the program reported "not
following"; the number of common followers did not match the app (73).
**Requirements.**
1. Find and fix the cause of the wrong numbers.
2. A separate graph for each account, then a combined graph of **mutual follows only**.
3. For each of the two accounts: how many people they can get to know through the other one
   (friends of B — mutual follow — whom A doesn't follow yet).
4. Both users upload their own data; the result must be clear and look good.

**Acceptance.** Numbers match the Instagram app; every picture is understandable without
explanations.
**Result.** The cause was in the data: an export with a limited date range has no older followers.
Completeness check added (`IncompleteExportWarning`); a follow between the two loaded accounts is
taken from either export; per-user and combined pictures; "can meet through" for both users.

### Prompt 4. A proper Python library

**Goal.** Turn the code into a library that other people can install and use with their own data
and a friend's data.
**Requirements.** Package structure, `pyproject.toml`, tests (pytest), README in Markdown,
a demo notebook, a license.
**Acceptance.** `pip install` from GitHub works; tests pass; README explains how to get the data
and how to use the library.
**Result.** Version 1.0: modules `loader`, `graph`, `report`, `plots`; tests; README; MIT license.

### Prompt 5. Publishing

**Goal.** Create the git repository, make the first commit and publish it on GitHub
(`khrrsttn0708/instagraph`); explain how to use the library on another computer.
**Result.** Repository published; installation with `pip install git+https://...`.

---

## Stage 3 — Course requirements

### Prompt 6. Meet the requirements of the course work

**Input.** The document with the requirements.
**Requirements.**
1. Specification file (spec-driven development) and the prompt history in the repository.
2. Logical modules; **every** function validates its input and raises errors.
3. OOP and functional style; numpy, scipy, pandas, matplotlib; own generators and decorators.
4. Full docstrings with examples for public objects, one-line docstrings for private ones.
5. README starts with a header in Ukrainian (subject, topic, authors), the rest in English.
6. An example on **real data** as a Jupyter notebook; the report.

**Acceptance.** All public objects have examples that run as tests; all tests pass.
**Result.** Version 1.1: `SPEC.md`; modules `validation` (decorator `@usernames`), `stats`,
`privacy`, `datasets`; generators; `functools.reduce`; doctests; notebook on anonymized real data.

### Prompt 7. Tests fail on GitHub

**Input.** GitHub Actions shows failed runs.
**Requirements.** Find the cause and make the automatic tests pass.
**Result.** Python 3.9 is no longer available on GitHub runners; the test matrix was changed to
3.10 / 3.12 / 3.13 and all runs pass.

### Prompt 8. Complete data

**Input.** New exports of both accounts with the date range "All time".
**Requirements.** Replace the real data in the repository (anonymized), re-run the example and
update the report.
**Result.** 60 shared friends, 70 common followers (the app shows 73).

### Prompt 9. Scope

**Requirements.**
1. Remove everything that is not in the feature list: the browser version and the command-line tool.
2. Node size must depend on the number of followers inside the graph (prompt 2, item 3).
3. The notebook on real data must show every analysis item of prompt 2.
4. Add a second example on another dataset and explain how to read every picture.

**Result.** The package keeps eight modules; the real-data notebook covers the degree histogram,
both centralities, common acquaintances and the shortest path; the second notebook repeats the
analysis on the sample data; every picture has a short reading guide.

---

## Examples of fixes made by the agent

| Problem | How it was found | Fix |
|---|---|---|
| A person who follows the account was shown as "not following" | comparison with the Instagram app | a follow between two loaded accounts is taken from either export; completeness check `IncompleteExportWarning` |
| Card text in `plot_pair` went outside the frame | looking at the picture | text moved and split into two lines |
| Labels of highlighted people overlapped | looking at the picture | labels only on request (`labels=True`) |
| Columns of the text report were not aligned for long usernames | output of `compare()` | width computed from the longest label |
| Values in docstring examples written before running them (reciprocity 0.778, Jaccard 0.38, betweenness 0.5) | doctests failed | replaced with the computed values (0.737, 0.5, 0.6) |
| `overlap_test` example on sample data was described as significant | doctest output (14 shared vs 12.7 expected) | example changed to show the real, not significant result |
| Anonymization test expected no common usernames | test failed: kept owners stay unchanged | expectation corrected |
| Examples did not work after `pip install` | sample data was outside the package | sample data moved to `instagraph/data` and added as package data |
| Tests did not run on GitHub | GitHub Actions log | Python 3.9 is not available any more → matrix 3.10 / 3.12 / 3.13 |
| Legend of the highlighted graph showed purple, but no purple dots were drawn | looking at the picture | legend shows only what is drawn; highlighted people get one colour |
