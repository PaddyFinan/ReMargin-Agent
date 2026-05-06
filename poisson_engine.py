import requests
import os
from dotenv import load_dotenv
from scipy.stats import poisson

load_dotenv()

def get_league_stats():
    api_key = os.getenv("FOOTBALL_DATA_KEY")
    url = "https://api.football-data.org/v4/competitions/SA/standings"
    headers = {"X-Auth-Token": api_key}

    response = requests.get(url, headers=headers)
    data = response.json()

    table = data["standings"][0]["table"]

    total_goals_scored = 0
    total_goals_conceded = 0
    total_games = 0
    team_stats = {}

    for team in table:
        name = team["team"]["shortName"]
        played = team["playedGames"]
        goals_for = team["goalsFor"]
        goals_against = team["goalsAgainst"]

        total_goals_scored += goals_for
        total_goals_conceded += goals_against
        total_games += played

        team_stats[name] = {
            "played": played,
            "avg_scored": round(goals_for / played, 4),
            "avg_conceded": round(goals_against / played, 4)
        }

    league_avg_scored = round(total_goals_scored / total_games, 4)

    return team_stats, league_avg_scored

def calculate_expected_goals(home_team, away_team, team_stats, league_avg):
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

    home_xg = (home["avg_scored"] / league_avg) * (away["avg_conceded"] / league_avg) * league_avg
    away_xg = (away["avg_scored"] / league_avg) * (home["avg_conceded"] / league_avg) * league_avg

    return {
        "home_team": home_team,
        "away_team": away_team,
        "home_xg": round(home_xg, 3),
        "away_xg": round(away_xg, 3)
    }

def run_poisson_model(home_team, away_team):
    team_stats, league_avg = get_league_stats()
    xg = calculate_expected_goals(home_team, away_team, team_stats, league_avg)

    if "error" in xg:
        return xg

    home_xg = xg["home_xg"]
    away_xg = xg["away_xg"]

    max_goals = 7
    prob_over_25 = 0
    prob_under_25 = 0
    scorelines = []

    for home_goals in range(max_goals):
        for away_goals in range(max_goals):
            prob = poisson.pmf(home_goals, home_xg) * poisson.pmf(away_goals, away_xg)
            total_goals = home_goals + away_goals

            scorelines.append({
                "score": f"{home_goals}-{away_goals}",
                "probability": round(prob * 100, 2)
            })

            if total_goals > 2.5:
                prob_over_25 += prob
            else:
                prob_under_25 += prob

    top_scorelines = sorted(scorelines, key=lambda x: x["probability"], reverse=True)[:5]

    return {
        "home_team": home_team,
        "away_team": away_team,
        "home_xg": home_xg,
        "away_xg": away_xg,
        "prob_over_25": round(prob_over_25 * 100, 1),
        "prob_under_25": round(prob_under_25 * 100, 1),
        "top_scorelines": top_scorelines
    }

result = run_poisson_model("Roma", "Fiorentina")
print(result)