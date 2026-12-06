# TF2 cheater masterlist

[`playerlist.masterlist.json`](https://raw.githubusercontent.com/zphrus/tf2-masterlist/main/playerlist.masterlist.json)
merges 15 public TF2 cheater lists and lists each account once. It is a
[TF2 Bot Detector playerlist (schema v3)](https://github.com/PazerOP/tf2_bot_detector/blob/master/schemas/v3/playerlist.schema.json),
so add its raw URL to any tool that reads playerlists.

## Entries

```json
{"steamid":"[U:1:426937]","attributes":["cheater"],"proof":["rijin: Azure","d3fc0n6-friend","d3fc0n6-vac"],"last_seen":{"player_name":"Azure","time":0}}
```

- `attributes` is `["cheater"]` when a confirmed list names the account and `["suspicious"]` when only the d3fc0n6
  lists name it. Those lists come from cheat group membership and shared friends, which is not proof. Tools that act
  on `cheater` alone skip the suspicious accounts.
- `proof` has one line per source in the form `list`, `list: alias` or `list: alias: group or detail`.
- An account stays in the list after a source drops it, and keeps that source's last proof line.
- `last_seen.player_name` is the first alias a source gives. `time` is 0 because the sources give no common time.
- `file_info.description` starts with the time the list last changed, in UTC.

## Sources

| Lists | What counts |
|---|---|
| vorobey-hackerpolice, naughtylist, shitlist, milenko-cumulative, tf2bd-trusted, wget-biglist, tf2bd-official, sleepy, sleepy-bots, sleepy-no-proof | playerlist entries marked `cheater` |
| rijin | RijiN `alias.json`, minus staff, YouTuber and personal-label groups |
| rijin-2026 | RijiN detection dump in `inputs/rijin-2026.json` |
| d3fc0n6-friend, d3fc0n6-group, d3fc0n6-vac | every entry of [d3fc0n6/CheaterList](https://github.com/d3fc0n6/CheaterList), as suspicious (no longer updated) |

## Valve staff and moderators

[`valve.json`](https://raw.githubusercontent.com/zphrus/tf2-masterlist/main/valve.json) lists Valve
employees and Steam moderators, keyed by SteamID64:

```json
{"76561197960265731": {"alias": "EJ", "sources": ["valve-group", "valve-badge", "steamdb2-devs", "valve-employees", "rijin"]}}
```

| Source | Where it comes from |
|---|---|
| valve-group, valve-badge, valve-news, steam-mods, community-mods | snapshots in `inputs/valve/`, edited by hand |
| steamdb2-mods, steamdb2-devs | [SteamDB2/Steam-Client](https://github.com/SteamDB2/Steam-Client/tree/master/Random) |
| valve-employees | [titaniummachine1/Cheater_Detection](https://github.com/titaniummachine1/Cheater_Detection) |
| rijin | RijiN `alias.json` entries whose group mentions Valve |

Each run refreshes every alias to the current Steam name through `GetPlayerSummaries`, with the key in the
`STEAM_API_KEY` repository secret. Without the key the previous aliases are kept. An account stays after a source
drops it, with that source still listed.

## Updating

The workflow in `.github/workflows/update.yml` checks the sources about every 2 hours, as GitHub schedules allow. The
list is rebuilt and committed only when a source has changed, so the time in `file_info.description` is when that last
happened. Raw downloads are kept in `cache/`, and a source that fails to download uses its last saved copy.

Build both locally with Python 3.9 or later:

```
python -I masterlist.py --cache cache --rijin2026 inputs/rijin-2026.json
python -I valve.py
```

Add `--offline` to build from `cache/` without downloading.
