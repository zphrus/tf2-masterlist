import json, os, re, sys, urllib.request
from pathlib import Path

GH = "https://raw.githubusercontent.com/"
SNAPSHOTS = {"valve-group": "ValveGroup.json", "valve-badge": "ValveBadge.json", "valve-news": "NewsAuthors.json",
             "steam-mods": "SUFMods.json", "community-mods": "CommunityModerators.json"}
ONLINE = {
    "steamdb2-mods": GH + "SteamDB2/Steam-Client/master/Random/SteamModerators.json",
    "steamdb2-devs": GH + "SteamDB2/Steam-Client/master/Random/SteamDevs.json",
    "valve-employees": GH + "titaniummachine1/Cheater_Detection/main/valve_employees_steamid64.txt",
    "rijin": GH + "mlkieran/RijiN/main/src/loader/loader_server/tf_cheater_list/alias.json",
}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "cheater-masterlist"}), timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def load(name, url, cache):
    path = Path(cache) / name
    try:
        text = get(url)
        path.write_text(text, encoding="utf-8")
        return text
    except Exception as e:
        print(f"{name}: download failed ({e}), using cache", file=sys.stderr)
        return path.read_text(encoding="utf-8") if path.exists() else ""


def main(cache="cache", out="valve.json"):
    Path(cache).mkdir(exist_ok=True)
    old = json.loads(Path(out).read_text(encoding="utf-8")) if Path(out).exists() else {}
    found = {n: Path("inputs/valve", f).read_text(encoding="utf-8") for n, f in SNAPSHOTS.items()}
    found |= {n: load(n, u, cache) for n, u in ONLINE.items()}
    rijin = {str(76561197960265728 + int(e["id"])): e.get("name") for e in json.loads(found.pop("rijin") or "[]")
             if "valve" in str(e.get("group", "")).lower() and e.get("id")}

    players = {}
    for source, ids in [(n, sorted(set(re.findall(r"7656119\d{10}", t)))) for n, t in found.items()] + [("rijin", sorted(rijin))]:
        for sid in ids:
            players.setdefault(sid, {"alias": (old.get(sid) or {}).get("alias") or rijin.get(sid) or "", "sources": []})["sources"].append(source)

    for sid, p in old.items():
        cur = players.setdefault(sid, {"alias": p["alias"], "sources": []})
        cur["sources"] += [s for s in p["sources"] if s not in cur["sources"]]

    key, ids = os.environ.get("STEAM_API_KEY"), sorted(players)
    for i in range(0, len(ids) if key else 0, 100):
        url = f"https://api.steampowered.com/ISteamUser/GetPlayerSummaries/v2/?key={key}&steamids={','.join(ids[i:i + 100])}"
        for p in json.loads(get(url))["response"]["players"]:
            players[p["steamid"]]["alias"] = p.get("personaname") or players[p["steamid"]]["alias"]

    players = {sid: players[sid] for sid in ids}
    if players == old:
        print("no change")
        return
    Path(out).write_text(json.dumps(players, ensure_ascii=False, indent=4) + "\n", encoding="utf-8")
    print(json.dumps({"total": len(players), "renamed": sum(players[s]["alias"] != (old.get(s) or {}).get("alias") for s in ids),
                      "new": len(set(ids) - set(old)), "removed": len(set(old) - set(ids)), "api": bool(key)}))


if __name__ == "__main__":
    main()
