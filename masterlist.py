import argparse, json, re, sys, urllib.request
from datetime import datetime, timezone
from pathlib import Path

GH = "https://raw.githubusercontent.com/"
REPO = GH + "zphrus/tf2-masterlist/main/playerlist.masterlist.json"
SOURCES = [
    ("vorobey-hackerpolice", "playerlist", GH + "AveraFox/Tom/main/playerlist.vorobey-hackerpolice.json"),
    ("naughtylist", "playerlist", GH + "H0xton1337/naughtylist-/main/playerlist.naughtylist.json"),
    ("shitlist", "playerlist", GH + "minein4/Shitlist/main/playerlist.shitlist.json"),
    ("milenko-cumulative", "playerlist", GH + "incontestableness/milenko-lists/master/playerlist.milenko-cumulative.json"),
    ("rijin", "alias", GH + "mlkieran/RijiN/main/src/loader/loader_server/tf_cheater_list/alias.json"),
    ("tf2bd-trusted", "playerlist", "https://trusted.roto.lol/v1/steamids"),
    ("wget-biglist", "playerlist", "https://gist.githubusercontent.com/wgetJane/0bc01bd46d7695362253c5a2fa49f2e9/raw/playerlist.biglist.json"),
    ("tf2bd-official", "playerlist", GH + "PazerOP/tf2_bot_detector/master/staging/cfg/playerlist.official.json"),
    ("sleepy", "playerlist", GH + "surepy/tf2db-sleepy-list/main/playerlist.sleepy.json"),
    ("sleepy-bots", "playerlist", GH + "surepy/tf2db-sleepy-list/main/playerlist.sleepy-bots.merged.json"),
    ("sleepy-no-proof", "playerlist", GH + "surepy/tf2db-sleepy-list/main/playerlist.sleepy-no-proof.json"),
    ("d3fc0n6-friend", "suspect", GH + "d3fc0n6/CheaterList/main/CheaterFriend/playerlist.cheaterfriend.json"),
    ("d3fc0n6-group", "suspect", GH + "d3fc0n6/CheaterList/main/Group/playerlist.group.json"),
    ("d3fc0n6-vac", "suspect", GH + "d3fc0n6/CheaterList/main/VAC/playerlist.vac.json"),
]
NOT_CHEAT = {g.lower() for g in [
    "Valve employee", "TF2 YouTuber", "YouTuber", "Friend of TF2 YouTuber (Aar)", "Friend of Jerma",
    "Friend of LazyPurple", "TF2 VA", "Furry Pound admin", "RGLgg admin", "Skial Mod", "Skial staff", "Owner of Skial",
    "Steam Moderator", "Owner of ScrapTF", "Blackwonder Owner", "Owner of potato mvm", "Owner of quicksell store",
    "MegaAC development", "STAC development", "bot detector developer", "Vorobey hacker police",
    "vorobey hacker reporter", "Pedo", "Nonce", "nonce o clock", "Convicted sex offender", "Jewish"]}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "cheater-masterlist"}), timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def account(value):
    text = str(value or "")
    if text.startswith("[U:1:"):
        return int(re.match(r"\d*", text[5:])[0] or 0)
    n = int(text) if text.isdigit() else 0
    return n - 76561197960265728 if n > 76561197960265728 else n if n < 2**32 else 0


def has_cheater(v):
    if isinstance(v, dict):
        return "cheater" in v or any(map(has_cheater, v.values()))
    return v == "cheater" or isinstance(v, list) and any(map(has_cheater, v))


def playerlist(text, everyone=False):
    for p in json.loads(text).get("players", []):
        if everyone or has_cheater(p):
            yield account(p.get("steamid")), (p.get("last_seen") or {}).get("player_name"), None


def alias(text):
    for e in json.loads(text):
        if (e.get("group") or "").lower() not in NOT_CHEAT:
            yield account(e.get("id")), e.get("name"), e.get("group")


def rijin_2026(text):
    for sid, e in json.loads(text).items():
        kinds = sorted({d.get("detection", "") for d in e.get("detections", [])})
        yield account(sid), None, f"{e.get('detection_count')} detections: " + "; ".join(kinds)


PARSERS = {"playerlist": playerlist, "suspect": lambda t: playerlist(t, True), "alias": alias, "rijin-2026": rijin_2026}


def load(name, url, cache, offline):
    path = cache and Path(cache) / name
    if not offline:
        try:
            text = get(url)
            if path:
                path.write_text(text, encoding="utf-8")
            return text
        except Exception as e:
            print(f"{name}: download failed ({e}), using cache", file=sys.stderr)
    return path.read_text(encoding="utf-8") if path and path.exists() else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache"), ap.add_argument("--offline", action="store_true"), ap.add_argument("--rijin2026")
    ap.add_argument("-o", default="playerlist.masterlist.json")
    a = ap.parse_args()
    if a.cache:
        Path(a.cache).mkdir(parents=True, exist_ok=True)
    inputs = [(n, k, load(n, u, a.cache, a.offline)) for n, k, u in SOURCES]
    if a.rijin2026:
        inputs.append(("rijin-2026", "rijin-2026", Path(a.rijin2026).read_text(encoding="utf-8")))

    players, counts = {}, {}
    for name, kind, text in inputs:
        if text is None:
            print(f"{name}: no data, skipped", file=sys.stderr)
            continue
        seen = set()
        for acc, nick, detail in PARSERS[kind](text):
            if acc and acc not in seen:
                seen.add(acc)
                p = players.setdefault(acc, {"steamid": f"[U:1:{acc}]", "attributes": ["suspicious"], "proof": []})
                if kind != "suspect":
                    p["attributes"] = ["cheater"]
                if nick:
                    p.setdefault("last_seen", {"player_name": nick, "time": 0})
                p["proof"].append(": ".join(filter(None, [name, nick, detail])))
        counts[name] = len(seen)

    out = Path(a.o)
    old = json.loads(out.read_text(encoding="utf-8")).get("players", []) if out.exists() else []
    for p in old:
        cur = players.setdefault(account(p["steamid"]), {"steamid": p["steamid"], "attributes": p["attributes"], "proof": []})
        listed = {line.split(": ")[0] for line in cur["proof"]}
        cur["proof"] += [line for line in p["proof"] if line.split(": ")[0] not in listed]
        if p["attributes"] == ["cheater"]:
            cur["attributes"] = ["cheater"]
        if "last_seen" in p:
            cur.setdefault("last_seen", p["last_seen"])

    players = [players[k] for k in sorted(players)]
    if old == players:
        print("no change")
        return
    cheaters = sum(p["attributes"] == ["cheater"] for p in players)
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    out.write_text(json.dumps({
        "$schema": GH + "PazerOP/tf2_bot_detector/master/schemas/v3/playerlist.schema.json",
        "file_info": {"authors": ["zphrus"], "title": "Cheater masterlist", "update_url": REPO, "description":
                      f"Updated {updated}. {len(players)} accounts from {len(counts)} lists: {cheaters} cheater, "
                      f"{len(players) - cheaters} suspicious. Proof names each source."},
        "players": players}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps({"updated": updated, "total": len(players), "cheater": cheaters,
                      "overlapping": sum(len(p["proof"]) > 1 for p in players), "lists": counts}))


if __name__ == "__main__":
    main()
