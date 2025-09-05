import os
import requests
import vdf
from rapidfuzz import fuzz, process
import argparse

# -----------------------------
# Steam helpers
# -----------------------------
def get_owned_steam_games(steam_key, steam_id):
    url = f"http://api.steampowered.com/IPlayerService/GetOwnedGames/v1/"
    params = {"key": steam_key, "steamid": steam_id, "include_appinfo": True}
    resp = requests.get(url, params=params).json()
    return resp.get("response", {}).get("games", [])

def get_steam_game_details(appid):
    url = f"https://store.steampowered.com/api/appdetails?appids={appid}"
    resp = requests.get(url).json()
    if resp.get(str(appid), {}).get("success"):
        data = resp[str(appid)]["data"]
        return {
            "name": data.get("name"),
            "cover": data.get("header_image"),
            "description": data.get("short_description")
        }
    return None

# -----------------------------
# RAWG helpers (with fuzzy match)
# -----------------------------
def get_rawg_game(name, rawg_key):
    url = f"https://api.rawg.io/api/games?key={rawg_key}&search={name}"
    resp = requests.get(url).json()
    results = resp.get("results", [])
    if not results:
        return {"name": name, "cover": None, "description": "No info found"}

    candidates = {g["name"]: g for g in results}
    best_match, score, _ = process.extractOne(name, candidates.keys(), scorer=fuzz.ratio)

    if score > 60:
        game = candidates[best_match]
        return {
            "name": game["name"],
            "cover": game.get("background_image"),
            "description": f"Released: {game.get('released')}, Rating: {game.get('rating')}"
        }
    else:
        return {"name": name, "cover": None, "description": "No good match found"}

def get_nonsteam_games(steamid3):
    path = os.path.expanduser(f"~/.local/share/Steam/userdata/{steamid3}/config/shortcuts.vdf")
    with open(path, "rb") as f:
        data = vdf.binary_load(f)

    return [game["AppName"] for _, game in data["shortcuts"].items()]

# -----------------------------
# Main function
# -----------------------------
def build_library(steam_key, steam_id, rawg_key, steamid3):
    library = []

    # Steam games
    print("Fetching Steam games...")
    steam_games = get_owned_steam_games(steam_key, steam_id)
    for g in steam_games:
        details = get_steam_game_details(g["appid"])
        if details:
            library.append(details)

    # Non-Steam games
    print("Fetching Non-Steam games...")
    nonsteam_titles = get_nonsteam_games(steamid3)
    for title in nonsteam_titles:
        details = get_rawg_game(title, rawg_key)
        library.append(details)

    return library

# -----------------------------
# CLI entrypoint
# -----------------------------
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build Steam + Non-Steam library with covers")
    parser.add_argument("--steam-key", required=True, help="Your Steam Web API key")
    parser.add_argument("--steam-id", required=True, help="Your SteamID64")
    parser.add_argument("--rawg-key", required=True, help="Your RAWG API key")
    parser.add_argument("--steamid3", required=True, help="Your Steam userdata folder name (the number inside userdata/)")

    args = parser.parse_args()

    all_games = build_library(args.steam_key, args.steam_id, args.rawg_key, args.steamid3)

    for g in all_games:
        print(f"{g['name']}: {g['cover']}")
