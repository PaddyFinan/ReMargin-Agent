import requests
import os
from dotenv import load_dotenv

load_dotenv()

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

    markets = data["bookmakerOdds"]["pinnacle"]["markets"]

    over_under = markets["1010"]

    over_odds = over_under["outcomes"]["1010"]["players"]["0"]["price"]
    under_odds = over_under["outcomes"]["1011"]["players"]["0"]["price"]

    return {
        "fixture_id": fixture_id,
        "over_odds": over_odds,
        "under_odds": under_odds
    }

def calculate_devig(over_odds, under_odds):
    implied_over = 1 / over_odds
    implied_under = 1 / under_odds

    total_implied = implied_over + implied_under

    devig_over = round((implied_over / total_implied) * 100, 1)
    devig_under = round((implied_under / total_implied) * 100, 1)

    vig = round((total_implied - 1) * 100, 2)

    return {
        "implied_over": round(implied_over * 100, 1),
        "implied_under": round(implied_under * 100, 1),
        "vig_percentage": vig,
        "devig_over": devig_over,
        "devig_under": devig_under
    }

def calculate_edge(model_prob_over, devig_over):
    edge = round(model_prob_over - devig_over, 1)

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
        "market_prob_over": devig_over,
        "edge": edge,
        "signal": signal,
        "risk_level": risk
    }

odds = fetch_match_odds("id1000002361061657")
devig = calculate_devig(odds["over_odds"], odds["under_odds"])
edge = calculate_edge(55.7, devig["devig_over"])

print("--- ODDS ---")
print(odds)
print()
print("--- DE-VIGGED MARKET ---")
print(devig)
print()
print("--- EDGE CALCULATION ---")
print(edge)