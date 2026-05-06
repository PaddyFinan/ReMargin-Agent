import anthropic
import requests
import os
import json
from dotenv import load_dotenv
from scipy.stats import poisson
from datetime import datetime, timedelta

load_dotenv()

client = anthropic.Anthropic()

def fetch_team_stats(team_name):
    api_key = os.getenv("FOOTBALL_DATA_KEY")
    url = "https://api.football-data.org/v4/competitions/SA/standings"
    headers = {"X-Auth-Token": api_key}

    response = requests.get(url, headers=headers)
    data = response.json()
    table = data["standings"][0]["table"]

    for team in table:
        name = team["team"]["shortName"]
        if team_name.lower() in name.lower():
            played = team["playedGames"]
            goals_for = team["goalsFor"]
            goals_against = team["goalsAgainst"]
            return {
                "team": name,
                "played": played,
                "avg_scored": round(goals_for / played, 4),
                "avg_conceded": round(goals_against / played, 4),
                "goals_for": goals_for,
                "goals_against": goals_against
            }

    return {"error": f"Team '{team_name}' not found"}

def get_league_stats():
    api_key = os.getenv("FOOTBALL_DATA_KEY")
    url = "https://api.football-data.org/v4/competitions/SA/standings"
    headers = {"X-Auth-Token": api_key}

    response = requests.get(url, headers=headers)
    data = response.json()

    total_goals = 0
    total_games = 0
    team_stats = {}

    standings = data["standings"]

    home_table = None
    away_table = None
    total_table = None

    for standing in standings:
        if standing["type"] == "HOME":
            home_table = standing["table"]
        elif standing["type"] == "AWAY":
            away_table = standing["table"]
        elif standing["type"] == "TOTAL":
            total_table = standing["table"]

    if total_table is None:
        total_table = standings[0]["table"]

    for team in total_table:
        name = team["team"]["shortName"]
        played = team["playedGames"]
        goals_for = team["goalsFor"]
        goals_against = team["goalsAgainst"]

        total_goals += goals_for
        total_games += played

        team_stats[name] = {
            "played": played,
            "avg_scored": round(goals_for / played, 4),
            "avg_conceded": round(goals_against / played, 4),
            "home_avg_scored": round(goals_for / played, 4),
            "home_avg_conceded": round(goals_against / played, 4),
            "away_avg_scored": round(goals_for / played, 4),
            "away_avg_conceded": round(goals_against / played, 4)
        }

    if home_table:
        for team in home_table:
            name = team["team"]["shortName"]
            if name in team_stats:
                played_home = team["playedGames"]
                if played_home > 0:
                    team_stats[name]["home_avg_scored"] = round(team["goalsFor"] / played_home, 4)
                    team_stats[name]["home_avg_conceded"] = round(team["goalsAgainst"] / played_home, 4)

    if away_table:
        for team in away_table:
            name = team["team"]["shortName"]
            if name in team_stats:
                played_away = team["playedGames"]
                if played_away > 0:
                    team_stats[name]["away_avg_scored"] = round(team["goalsFor"] / played_away, 4)
                    team_stats[name]["away_avg_conceded"] = round(team["goalsAgainst"] / played_away, 4)

    league_avg = round(total_goals / total_games, 4)
    return team_stats, league_avg

def run_poisson_model(home_team, away_team):
    team_stats, league_avg = get_league_stats()

    home = None
    away = None

    for name, stats in team_stats.items():
        if home_team.lower() in name.lower():
            home = stats
        if away_team.lower() in name.lower():
            away = stats

    if not home:
        return {"error": f"Home team '{home_team}' not found"}
    if not away:
        return {"error": f"Away team '{away_team}' not found"}

    home_attack = home.get("home_avg_scored", home["avg_scored"])
    home_defence = home.get("home_avg_conceded", home["avg_conceded"])
    away_attack = away.get("away_avg_scored", away["avg_scored"])
    away_defence = away.get("away_avg_conceded", away["avg_conceded"])

    home_xg = (home_attack / league_avg) * (away_defence / league_avg) * league_avg
    away_xg = (away_attack / league_avg) * (home_defence / league_avg) * league_avg

    max_goals = 7
    prob_over_25 = 0
    prob_under_25 = 0
    scorelines = []

    for hg in range(max_goals):
        for ag in range(max_goals):
            prob = poisson.pmf(hg, home_xg) * poisson.pmf(ag, away_xg)
            scorelines.append({
                "score": f"{hg}-{ag}",
                "probability": round(float(prob) * 100, 2)
            })
            if hg + ag > 2.5:
                prob_over_25 += prob
            else:
                prob_under_25 += prob

    top_scorelines = sorted(scorelines, key=lambda x: x["probability"], reverse=True)[:5]

    return {
        "home_team": home_team,
        "away_team": away_team,
        "home_xg": round(float(home_xg), 3),
        "away_xg": round(float(away_xg), 3),
        "prob_over_25": round(float(prob_over_25) * 100, 1),
        "prob_under_25": round(float(prob_under_25) * 100, 1),
        "top_scorelines": top_scorelines,
        "model_version": "Poisson v1 — season averages"
    }

def fetch_fixture_id(home_team, away_team):
    api_key = os.getenv("ODDSPAPI_KEY")
    url = "https://api.oddspapi.io/v4/fixtures"

    today = datetime.now().strftime("%Y-%m-%d")
    in_nine_days = (datetime.now() + timedelta(days=9)).strftime("%Y-%m-%d")

    params = {
        "apiKey": api_key,
        "sportId": 10,
        "from": today,
        "to": in_nine_days
    }

    response = requests.get(url, params=params)
    data = response.json()

    if isinstance(data, dict):
        fixtures = data.get("data", data.get("fixtures", []))
    else:
        fixtures = data

    for fixture in fixtures:
        if not isinstance(fixture, dict):
            continue

        p1 = (fixture.get("participant1Name") or "").lower()
        p2 = (fixture.get("participant2Name") or "").lower()
        p1s = (fixture.get("participant1ShortName") or "").lower()
        p2s = (fixture.get("participant2ShortName") or "").lower()

        home_match = home_team.lower() in p1 or home_team.lower() in p1s
        away_match = away_team.lower() in p2 or away_team.lower() in p2s

        if home_match and away_match and fixture.get("hasOdds"):
            return {
                "fixture_id": fixture["fixtureId"],
                "home_team": fixture["participant1Name"],
                "away_team": fixture["participant2Name"],
                "start_time": fixture["startTime"],
                "tournament": fixture.get("tournamentName", "")
            }

    return {"error": f"No upcoming fixture found for {home_team} vs {away_team}"}

def fetch_match_odds(fixture_id):
    api_key = os.getenv("ODDSPAPI_KEY")
    url = "https://api.oddspapi.io/v4/odds"

    params = {
        "apiKey": api_key,
        "fixtureId": fixture_id,
        "bookmakers": "pinnacle"
    }

    response = requests.get(url, params=params)
    data = response.json()

    try:
        markets = data["bookmakerOdds"]["pinnacle"]["markets"]
        over_under = markets["1010"]
        over_odds = over_under["outcomes"]["1010"]["players"]["0"]["price"]
        under_odds = over_under["outcomes"]["1011"]["players"]["0"]["price"]

        return {
            "fixture_id": fixture_id,
            "over_odds": over_odds,
            "under_odds": under_odds
        }
    except KeyError:
        return {"error": "Over/Under 2.5 odds not available for this fixture"}

def calculate_devig(over_odds, under_odds):
    implied_over = 1 / over_odds
    implied_under = 1 / under_odds
    total_implied = implied_over + implied_under

    return {
        "implied_over": round(implied_over * 100, 1),
        "implied_under": round(implied_under * 100, 1),
        "vig_percentage": round((total_implied - 1) * 100, 2),
        "devig_over": round((implied_over / total_implied) * 100, 1),
        "devig_under": round((implied_under / total_implied) * 100, 1)
    }

def calculate_edge(model_prob_over, market_prob_over):
    edge = round(model_prob_over - market_prob_over, 1)

    if edge > 3:
        signal = "Edge detected — Over looks underpriced"
        risk = "Low"
    elif edge < -3:
        signal = "Edge detected — Under looks underpriced"
        risk = "Low"
    else:
        signal = "No meaningful edge — market and model agree"
        risk = "High"

    return {
        "model_prob_over": model_prob_over,
        "market_prob_over": market_prob_over,
        "edge": edge,
        "signal": signal,
        "risk_level": risk
    }

def fetch_kalshi_ou_price():
    # HARDCODED DEMO VALUE - Napoli vs Bologna, May 11 2026
    # This is not live data. Hardcoded to demonstrate output format only.
    # Goal: expand to live prediction market API integration across all fixtures
    # See README for full context on what was attempted and what's next
    return {
        "over_yes_cents": 50,
        "under_no_cents": 52,
        "market": "Over 2.5 goals scored",
        "source": "Kalshi (demo — hardcoded)",
        "url": "https://kalshi.com/markets/kxserieagame/serie-a-game/kxserieagame-26may11napbfc"
    }

def compare_kalshi_vs_pinnacle(devig_over, devig_under, kalshi_over_cents, kalshi_under_cents):
    pinnacle_over_cents = round(devig_over, 1)
    pinnacle_under_cents = round(devig_under, 1)

    over_diff = round(kalshi_over_cents - pinnacle_over_cents, 1)
    under_diff = round(kalshi_under_cents - pinnacle_under_cents, 1)

    if abs(over_diff) <= 3 and abs(under_diff) <= 3:
        consensus = "Pinnacle and Kalshi agree — dual market confirmation"
    else:
        consensus = "Pinnacle and Kalshi diverge — markets disagree"

    return {
        "pinnacle_over_cents": pinnacle_over_cents,
        "pinnacle_under_cents": pinnacle_under_cents,
        "kalshi_over_cents": kalshi_over_cents,
        "kalshi_under_cents": kalshi_under_cents,
        "over_diff": over_diff,
        "under_diff": under_diff,
        "consensus": consensus
    }

tools = [
    {
        "name": "fetch_team_stats",
        "description": "Fetches live Serie A season statistics for a given team.",
        "input_schema": {
            "type": "object",
            "properties": {
                "team_name": {"type": "string", "description": "The name of the Serie A team."}
            },
            "required": ["team_name"]
        }
    },
    {
        "name": "run_poisson_model",
        "description": "Runs a Poisson probability model for a Serie A match using home/away split statistics.",
        "input_schema": {
            "type": "object",
            "properties": {
                "home_team": {"type": "string", "description": "The home team name."},
                "away_team": {"type": "string", "description": "The away team name."}
            },
            "required": ["home_team", "away_team"]
        }
    },
    {
        "name": "fetch_fixture_id",
        "description": "Finds the fixture ID for an upcoming match. Always call this before fetching odds.",
        "input_schema": {
            "type": "object",
            "properties": {
                "home_team": {"type": "string", "description": "The home team name."},
                "away_team": {"type": "string", "description": "The away team name."}
            },
            "required": ["home_team", "away_team"]
        }
    },
    {
        "name": "fetch_match_odds",
        "description": "Fetches live Pinnacle odds for a specific fixture. Requires fixture_id from fetch_fixture_id.",
        "input_schema": {
            "type": "object",
            "properties": {
                "fixture_id": {"type": "string", "description": "The fixture ID from fetch_fixture_id."}
            },
            "required": ["fixture_id"]
        }
    },
    {
        "name": "calculate_devig",
        "description": "Removes bookmaker margin to get true market implied probability. Call after fetch_match_odds.",
        "input_schema": {
            "type": "object",
            "properties": {
                "over_odds": {"type": "number", "description": "Decimal odds for Over 2.5."},
                "under_odds": {"type": "number", "description": "Decimal odds for Under 2.5."}
            },
            "required": ["over_odds", "under_odds"]
        }
    },
    {
        "name": "calculate_edge",
        "description": "Compares Poisson model probability against de-vigged market probability to calculate edge.",
        "input_schema": {
            "type": "object",
            "properties": {
                "model_prob_over": {"type": "number", "description": "Over 2.5 probability from Poisson model."},
                "market_prob_over": {"type": "number", "description": "De-vigged Over 2.5 probability from market."}
            },
            "required": ["model_prob_over", "market_prob_over"]
        }
    },
    {
        "name": "fetch_kalshi_ou_price",
        "description": "Fetches the Kalshi Over/Under 2.5 goals contract price in cents. Demo hardcoded value — see README.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "compare_kalshi_vs_pinnacle",
        "description": "Compares Kalshi prediction market prices against Pinnacle de-vigged probabilities in cents. Call after fetch_kalshi_ou_price.",
        "input_schema": {
            "type": "object",
            "properties": {
                "devig_over": {"type": "number", "description": "De-vigged Over probability from Pinnacle as percentage."},
                "devig_under": {"type": "number", "description": "De-vigged Under probability from Pinnacle as percentage."},
                "kalshi_over_cents": {"type": "number", "description": "Kalshi Over 2.5 Yes price in cents."},
                "kalshi_under_cents": {"type": "number", "description": "Kalshi Under 2.5 No price in cents."}
            },
            "required": ["devig_over", "devig_under", "kalshi_over_cents", "kalshi_under_cents"]
        }
    }
]

def run_tool(tool_name, tool_input):
    if tool_name == "fetch_team_stats":
        return fetch_team_stats(tool_input["team_name"])
    elif tool_name == "run_poisson_model":
        return run_poisson_model(tool_input["home_team"], tool_input["away_team"])
    elif tool_name == "fetch_fixture_id":
        return fetch_fixture_id(tool_input["home_team"], tool_input["away_team"])
    elif tool_name == "fetch_match_odds":
        return fetch_match_odds(tool_input["fixture_id"])
    elif tool_name == "calculate_devig":
        return calculate_devig(tool_input["over_odds"], tool_input["under_odds"])
    elif tool_name == "calculate_edge":
        return calculate_edge(tool_input["model_prob_over"], tool_input["market_prob_over"])
    elif tool_name == "fetch_kalshi_ou_price":
        return fetch_kalshi_ou_price()
    elif tool_name == "compare_kalshi_vs_pinnacle":
        return compare_kalshi_vs_pinnacle(
            tool_input["devig_over"],
            tool_input["devig_under"],
            tool_input["kalshi_over_cents"],
            tool_input["kalshi_under_cents"]
        )
    else:
        return {"error": f"Unknown tool: {tool_name}"}

conversation_history = []

print("ReMargin Agent ready.")
print("Try: 'Analyse Napoli vs Bologna for Over/Under edge'")
print("Type 'quit' to exit.")
print()

while True:
    user_message = input("You: ")

    if user_message == "quit":
        break

    conversation_history.append({
        "role": "user",
        "content": user_message
    })

    while True:
        response = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=2048,
            system="""You are ReMargin, a quantitative football analysis assistant specialising in Serie A.

When asked to analyse a match for edge, always follow this sequence:
1. Run the Poisson model to get model probabilities (uses season averages)
2. Fetch the fixture ID for the match
3. Fetch the Pinnacle odds using that fixture ID
4. De-vig the odds to get market implied probabilities in cents
5. Calculate the edge between model and market
6. Fetch the Kalshi Over/Under contract price in cents
7. Compare Kalshi vs Pinnacle prices to show market consensus
8. Present a clean output card showing all three layers: model probability vs sportsbook implied price vs prediction market price. Express everything in cents where possible for direct comparison. Always note that the model uses home/away split statistics.

Always complete the full pipeline before responding. Be precise and analytical.""",
            tools=tools,
            messages=conversation_history
        )

        if response.stop_reason == "tool_use":
            tool_calls = [block for block in response.content if block.type == "tool_use"]

            conversation_history.append({
                "role": "assistant",
                "content": response.content
            })

            tool_results = []
            for tool_call in tool_calls:
                result = run_tool(tool_call.name, tool_call.input)
                print(f"  → {tool_call.name}: done")
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_call.id,
                    "content": json.dumps(result)
                })

            conversation_history.append({
                "role": "user",
                "content": tool_results
            })

        else:
            claude_response = response.content[0].text
            conversation_history.append({
                "role": "assistant",
                "content": claude_response
            })
            print()
            print("ReMargin: " + claude_response)
            print()
            break