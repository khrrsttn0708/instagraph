"""Generate the fake exports in ``instagraph/data/sample/`` (no real people inside).

    python scripts/make_sample_data.py

Three friends: anna, max and kate. They follow each other partly, have their
own and shared friends, fans and accounts that don't follow back. The folder
``max_last_year`` is max's export made with the date range "Last year" - it
shows the incomplete-export warning.
"""
import json
import random
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "instagraph" / "data" / "sample"
rng = random.Random(2026)

FIRST = ["olena", "ivan", "sofia", "taras", "maria", "dmytro", "iryna", "andrii", "yulia", "oleh",
         "kateryna", "bohdan", "nastia", "roman", "daryna", "maks", "viktoria", "nazar", "solomiia",
         "yurii", "khrystyna", "denys", "zlata", "artem", "veronika", "ostap", "alina", "pavlo",
         "liliia", "marko", "diana", "vlad", "polina", "stepan", "orysia", "ihor", "uliana", "lev"]
STYLES = ["{n}", "{n}_{k}", "{n}.{k}", "_{n}_", "{n}{d}", "its.{n}", "{n}_ph", "{n}.art", "the_{n}", "{n}__{d}"]
SURN = ["koval", "bondar", "shevch", "melnyk", "tkach", "kravets", "moroz", "lysenko", "savch", "hrytsenko"]
BRANDS = ["coffee.lviv", "lviv.events", "travel.ua", "bookclub.lviv", "street.food.ua", "photo.daily",
          "music.vibes", "art.space", "runclub.lviv", "cinema.city", "memes.ua", "plants.home",
          "design.daily", "tech.news.ua", "yoga.studio", "vintage.shop", "bakery.lviv", "the.museum"]


def make_people(n):
    names = set()
    while len(names) < n:
        style = rng.choice(STYLES)
        names.add(style.format(n=rng.choice(FIRST), k=rng.choice(SURN), d=rng.randint(1, 99)))
    return sorted(names)


def ts(year_from=2019, year_to=2026):
    start = datetime(year_from, 1, 1, tzinfo=timezone.utc).timestamp()
    end = datetime(year_to, 12, 1, tzinfo=timezone.utc).timestamp()
    return int(rng.uniform(start, end))


def write(owner, followers, following, since=None):
    folder = ROOT / owner
    folder.mkdir(parents=True, exist_ok=True)
    followers_json = []
    for user, t in sorted(followers.items(), key=lambda x: -x[1]):
        if since and t < since:
            continue
        followers_json.append({"title": "", "media_list_data": [], "string_list_data": [
            {"href": f"https://www.instagram.com/{user}", "value": user, "timestamp": t}]})
    following_json = {"relationships_following": [
        {"title": user, "string_list_data": [{"href": f"https://www.instagram.com/_u/{user}", "timestamp": t}]}
        for user, t in sorted(following.items(), key=lambda x: -x[1])]}
    (folder / "followers_1.json").write_text(json.dumps(followers_json, indent=2), encoding="utf-8")
    (folder / "following.json").write_text(json.dumps(following_json, indent=2), encoding="utf-8")


def main():
    people = make_people(260)
    rng.shuffle(people)
    pool = iter(people)
    take = lambda n: [next(pool) for _ in range(n)]

    all3 = take(4)
    anna_max, anna_kate, max_kate = take(10), take(14), take(5)
    friends = {
        "anna": all3 + anna_max + anna_kate + take(42),
        "max": all3 + anna_max + max_kate + take(26),
        "kate": all3 + anna_kate + max_kate + take(30),
    }
    data = {o: ({}, {}) for o in friends}          # owner -> (followers, following)
    for owner, fr in friends.items():
        followers, following = data[owner]
        for p in fr:
            followers[p] = ts()
            following[p] = ts()
        for p in take(rng.randint(8, 16)):          # fans
            followers[p] = ts()
        for p in take(rng.randint(15, 30)) + rng.sample(BRANDS, 9):  # don't follow back
            following[p] = ts()

    def follow(a, b):
        data[a][1][b] = ts(2019, 2021)
        data[b][0][a] = data[a][1][b]

    follow("anna", "max"); follow("max", "anna")
    follow("anna", "kate"); follow("kate", "anna")
    follow("max", "kate")                           # kate doesn't follow max back
    for p in rng.sample(friends["kate"], 6):        # max follows some of kate's friends already
        data["max"][1].setdefault(p, ts())

    for owner, (followers, following) in data.items():
        write(owner, followers, following)
    since = datetime(2025, 12, 15, tzinfo=timezone.utc).timestamp()
    write("max_last_year", data["max"][0], data["max"][1], since=since)
    print("written to", ROOT)


if __name__ == "__main__":
    main()
