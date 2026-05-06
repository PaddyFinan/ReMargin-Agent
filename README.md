# ReMargin — AI Agent Intelligence Layer (V1)

## What is ReMargin?

ReMargin is a quantitative decision-intelligence platform that audits sportsbook lines and prediction market contracts using independent statistical models. Think of it as a financial advisor for prediction markets like Kalshi and Polymarket — not a sports betting app, not a picks platform, not a tipster service. I'm attempting to build something away from the "sports betting" hype and more into price analysis of the new boom of prediction markets.

Prediction markets like Kalshi and Polymarket are the fastest growing financial instrument in sports right now, but nobody is treating them with analytical rigour. Every existing tool either aggregates odds or gives you a verdict with no methodology shown. ReMargin is built on a different philosophy — show every step of the math, show the confidence range, show the calibration. Treat the user like an intelligent adult who wants to understand the market, not a consumer who wants to be told what to do.

The core idea: sportsbook data is used as the research data, whereas the Prediction market contracts are the product. We run an independent probability model, compare it against the sharpest sportsbook in the world (Pinnacle), de-vig their lines to get true market implied probability, and then compare that against what the prediction market is actually pricing the contract at. The gap between those three numbers is the signal. Eventually we will want to aggregate all sportsbook prices and compare to prediction market prices - comparing those 2 aggregates to our model.

---

## What this repository is

To preface — this repository is not ReMargin. It's the beginning of it.
ReMargin is a startup I've been building out for a while now. The full vision is an app with a real product experience, real design, and a lot more going on under the hood than what's in this code. This Python agent is just the analytical engine — the part I needed to build first to prove the concept was real before asking anyone to join me.

I'm not a software engineer. I'm an economics student who taught himself enough Python to build this because I believed in the idea enough to try. If you're reading this, it means I got far enough to put it on GitHub and ask for help.
That's honestly what this is — me asking for help. If you look at this code and you can see what it could become, I'd love to talk.

Anyways, lets get to it.

This is the AI agent intelligence layer — the analytical brain of ReMargin. It is not a web app, not a mobile app, and farrrr from a finished product. It is a working Python based AI agent that demonstrates the full analytical pipeline of our Minimum Viable Product end to end.

If you're reading this as a potential technical cofounder, this is what I built to show you what I'm thinking, how far I got, and exactly where I need you.

---

## Why an AI agent — not just a script

This was a deliberate architectural decision worth explaining.

Most sports analytics tools are rigid pipelines. Data in, calculation out, fixed output. No intelligence and no adaptability. I built ReMargin as an agentic AI system instead — meaning the AI model (Claude) sits at the centre and orchestrates a set of tools autonomously. It decides which tools to call, in what order, and how to present the output based on what data is actually available.

The practical difference showed up immediately in testing. When Pinnacle odds weren't available for a fixture, a pipeline would crash or return an empty error. The ReMargin agent reasoned about the missing data, adapted its output, reduced its confidence rating, and gave conditional buy triggers instead — "strong buy if Pinnacle de-vigged lands below 52 cents when odds post." That's judgement, not just computation.

The agentic architecture also makes the system modular by design. A new tool — player injury feed, closing line tracker, correlation matrix — plugs straight into the agent without touching the orchestration layer. The intelligence scales with the data. In other words, this is just the foundation and it is very expandable. 

---

## What the agent does right now

One command. Eight tools. Fully autonomous.

You type: Analyse Napoli vs Bologna for Over/Under edge

The agent does this on its own, in sequence:

1. Runs the Poisson probability model on live Serie A standings data
2. Finds the fixture ID for the match automatically
3. Fetches live Pinnacle odds via OddsPapi (free tier sorry for being cheap)
4. De-vigs the Pinnacle odds to remove their margin and get true market implied probability
5. Calculates the edge between model probability and market probability
6. Fetches the Kalshi Over/Under contract price (see Kalshi section below)
7. Compares Pinnacle and Kalshi prices for dual market consensus
8. Outputs a three-layer analytical card — model vs sportsbook vs prediction market, everything in cents

The output looks like this:

You: Analyse Napoli vs Bologna for Over/Under edge
  → run_poisson_model: done
  → fetch_fixture_id: done
  → fetch_match_odds: done
  → calculate_devig: done
  → calculate_edge: done
  → fetch_kalshi_ou_price: done
  → compare_kalshi_vs_pinnacle: done

ReMargin: ---

## 📊 NAPOLI vs BOLOGNA | Over/Under 2.5 Analysis

| Layer | Over 2.5 | Under 2.5 |
|-------|----------|-----------|
| **🎯 Poisson Model** | **42.5¢** | **57.4¢** |
| **📈 Pinnacle (de-vigged)** | 48.6¢ | 51.4¢ |
| **🔮 Kalshi** | 50¢ | 52¢ |

---

### ⚡ EDGE DETECTED: UNDER 2.5

| Metric | Value |
|--------|-------|
| **Model vs Market Gap** | **+6.1¢** on Under |
| **Signal** | Under looks underpriced |
| **Risk Level** | Low |

---

### 📐 Model Inputs

| Team | xG |
|------|-----|
| Napoli (H) | 1.45 |
| Bologna (A) | 0.94 |
| **Combined xG** | **2.39** |

**Top Scorelines:**
1. 1-0 (13.3%)
2. 1-1 (12.5%)
3. 2-0 (9.6%)
4. 0-0 (9.2%)
5. 2-1 (9.0%)

---

### 🔍 Market Consensus

✅ **Pinnacle & Kalshi aligned** — Both markets price Under 2.5 at ~51-52¢

However, **both markets appear to overprice Over 2.5** compared to my Poisson model. The 6.1¢ edge on Under suggests the market is underweighting Napoli's defensive solidity at home against a Bologna side that struggles to score on the road.

---

### 💡 Recommendation

**UNDER 2.5 @ 51.4¢ (implied)** — Model sees true probability at 57.4¢

The combined xG of 2.39 sits right at the threshold, but the Poisson distribution with these specific lambda values favours low-scoring outcomes. Napoli's home defensive profile and Bologna's away xG output support the Under.



---

## The Poisson model
Before we get into the model, I want to preface by stating this is lean on purpose. I created this model to do one league (Serie A), one Market (Over/Under 2.5 goals scored), using one seasons stats (2025/26). This was all on purpose so this could be used as our MVP - a model that runs correctly, but desparately needs to be added into.

The model uses a Poisson probability distribution — the standard mathematical framework for predicting football scorelines. It takes each team's attacking and defensive rates, normalises them against the league average, generates expected goals for each team, then runs a 7x7 scoreline probability matrix to calculate Over/Under 2.5 probability.

Current version: Poisson v1 — season total averages.

What I wanted to build: Home/away split — using a team's home goals scored/conceded specifically when they're at home, and their away goals scored/conceded when they're away. Home advantage is real and the model should reflect it. The data exists on Football-Data.org but it's behind their paid tier. I'm on the free tier. That's on me for being cheap.

What's actually running: Season total averages for all four rates. The model works and the output is meaningful, but it's less accurate than it would be with the home/away split. This is the first thing to fix. 

---

## Data sources 
I'd also like to preface this saying I used only limited free sources. If you know better free API's with more football data I'm all ears. However, I will say I will cover all API expenses of the potential technical cofounder should he be interested in taking this on.

**Football-Data.org (free tier)**
Provides live Serie A standings, team statistics, goals scored and conceded. Free tier gives TOTAL standings only — no home/away breakdown. Paid tier unlocks the split. We need the paid tier.

**OddsPapi / Pinnacle (free tier)**
OddsPapi aggregates odds from 200+ bookmakers. We use Pinnacle specifically — the sharpest bookmaker in the world and the industry benchmark for true market probability. Free tier available.

Honest problem: even on the free tier, Pinnacle odds were not available for most Serie A fixtures. A lot of matches returned empty odds data. This significantly limits how many fixtures the agent can run a full analysis on at any given time. This needs a more robust odds data solution — whether that's upgrading OddsPapi, switching to The Odds API Business tier ($99/month, full Serie A coverage), or another source. 

**Kalshi (hardcoded demo)**

This is the honest part.

I can see on the Kalshi app that they price Over/Under 2.5 goals contracts for Serie A fixtures. For Napoli vs Bologna on May 11 2026, the live prices were Yes 50c / No 52c. I wanted to pull that automatically via API.

Here is what I tried and where I hit walls:

- OddsPapi maps Kalshi moneyline (match result) contracts fine. Over/Under 2.5 goals contracts are not mapped in their system for this fixture.
- Kalshi's public API returns match result markets for the KXSERIEAGAME series but not the total goals markets, even though those contracts clearly exist on the app.
- The Kalshi Python SDK installed and connected successfully but returned None for price data without authentication.
- Searched across multiple event tickers and pagination — the Over/Under contract exists on the app but we could not locate its API endpoint.

What is in the code: the fetch_kalshi_ou_price() function returns hardcoded values (50c / 52c) from the Napoli vs Bologna market. This is explicitly there to demonstrate what the output card looks like when live Kalshi data is flowing — not to pretend we have live data. The function comment says this clearly. The agent also flags it in its output.

If you can solve the Kalshi Over/Under API integration, that is the single biggest unlock for the product. Polymarket is the other target. My main focus for this project is to work with prediction markets, not bookmakers. 

---

## Known limitations — being fully transparent

I want to be explicit about where V1 falls short because transparency here is more useful than overselling what we have.

**1. Pinnacle odds coverage is thin**
Most upcoming Serie A fixtures don't have Pinnacle odds available on the free OddsPapi tier. The agent handles this gracefully but you can't run a full three-layer analysis on most games. Needs a better odds data source.

**2. No home/away split in the Poisson model**
Explained above. Football-Data.org free tier only. Season averages are a reasonable proxy but a proper model uses venue-specific rates.

**3. Kalshi integration is hardcoded**
Explained above. The architecture is there, the output format is right, the live data connection is the missing piece.

**4. Serie A only, Over/Under 2.5 only**
Intentional for V1. One league, one market, get it right before expanding.

**5. No database, no persistence**
Every analysis runs fresh. No storage of historical model outputs, no tracking of edge vs actual results, no calibration data being collected. This is the single biggest thing holding back model improvement over time.

---

## Roadmap

**Phase 1 — Current (what you are reading)**
Poisson probability engine for Serie A Over/Under 2.5. Live Pinnacle odds de-vig via OddsPapi. Edge calculation. Kalshi comparison layer (hardcoded demo). Single market, single league. AI agent orchestration.

**Phase 2 — Model accuracy**
Home/away split — upgrade Football-Data.org or find a free alternative with venue-specific stats. Form weighting — recent games weighted more heavily than early season results. Moneyline and Asian handicap outputs — already available from the Poisson scoreline matrix, just need extracting and a de-vig pipeline for three-outcome markets.

**Phase 3 — Data pipeline**
Solve the Kalshi Over/Under API. Add Polymarket. Database layer to store every model output alongside actual match results. This is the calibration data that makes the model better over time.

**Phase 4 — Regression calibration**
After a full season of stored model predictions vs actual results, train a logistic regression to measure and correct systematic model bias. Adjustment factors for fixture congestion, head to head history, managerial changes. Publish calibration metrics — Brier scores, reliability diagrams. This is what separates a toy model from a credible one.

**Phase 5 — Multi-league and platform**
Premier League, La Liga, Bundesliga, Ligue 1 — same pipeline, different competition codes. Diffeent markets such as moneylines, spreads, team goals, Player props using Poisson applied to individual statistics. Price movement model on prediction market contracts. Full web application. Advisor marketplace.

**Phase 6 — Full Product**

Two-layer UX — Journey 1 is a clean match and player intelligence browse experience (FotMob meets Bloomberg). Zero model outputs visible. A subtle edge indicator signals when meaningful edge has been identified without revealing it. Journey 2 is the full quantitative analysis layer, user-initiated, never pushed — model probability, de-vigged implied odds, prediction market contract price, edge in cents, confidence range with sample size, numbered key factors, risk disclosures. No star ratings, no bet buttons, no sportsbook links. A research note.

Price Movement Probability Indicator — a separate but connected model that projects the probability a contract price reaches a target value before kickoff, trained on proprietary data collected passively from day one.

Correlated position builder — shows how two prediction market positions move together via correlation matrix. Portfolio thinking, not parlay building.

Advisor marketplace — credentialed sports traders publish their own models, qualified by calibration quality not win records. Professional accreditation, not tipster leaderboard.

Revenue model — subscription only. No affiliate links, no bet buttons, no sportsbook partnerships. Ever.

---

---

## How to run it

Requirements:
- Python 3.11+
- API keys in a .env file (see .env.example)

Setup:

git clone https://github.com/yourusername/remargin-agent
cd remargin-agent
python3 -m venv venv
source venv/bin/activate
pip install anthropic python-dotenv requests scipy kalshi-python cryptography

Run:

python3 remargin_agent.py

Then type any upcoming Serie A fixture:

Analyse Napoli vs Bologna for Over/Under edge
Analyse Inter vs Milan for Over/Under edge
Analyse Juventus vs Roma for Over/Under edge

---

## Who built this and why

I'm Padraic, 22, economics student at CU Boulder finishing May 2026, moving to Milan to study Accounting and Financial Management at Bocconi 2026-2028. Serie A is the MVP market partly because of that.
I built ReMargin because I think prediction markets are the most underserved financial product in sports right now. Every app in this space is either a sportsbook aggregator, a tipster platform, or a picks service with affiliate revenue baked into every recommendation. None of them show the math. None of them treat the user like an intelligent adult. None of them are built around prediction markets as a legitimate financial instrument rather than a side door into gambling.
ReMargin is what a Goldman Sachs research note would look like if it covered Kalshi football contracts. The gap between what the market prices a contract at and what an independent model says it should be worth — that gap, shown transparently with confidence ranges and calibration history — is the product.
I have no formal software engineering background. I built this agent learning Python, API integration, and agentic AI from scratch because I needed to prove the concept was buildable before asking anyone else to believe in it. If I can build the intelligence layer, a strong technical cofounder can build the product around it.

---

## Technical cofounder brief

What I need: someone who can take this Python agent and turn it into a production backend — FastAPI or Flask, PostgreSQL database, scheduled jobs running the pipeline automatically on every upcoming fixture, proper error handling and logging. Then a React/Next.js frontend on top of that API displaying the output card in the Bloomberg meets Robinhood aesthetic the product deserves.

But more specifically — someone who understands statistical modeling deeply enough to own the math, not just implement it. The Poisson engine needs a home/away split, form weighting, and eventually logistic regression calibration. The price movement probability model needs to be designed from scratch. The Kalshi and Polymarket API integrations need solving properly.

What I bring: the analytical model, the agent architecture, the product vision, domain knowledge, and the ability to build the frontend alongside you using AI dev tools.

I'm also aware that models like this already exist and there are thousands of apps and X accounts employing them to give users 'statistical sports betting advice.' That's not where my vision is. My vision is in the future of prediction markets — building something that functions as a genuine financial tool, not a tipster service. Something that doesn't say 'bet this at -120' but instead breaks down the full picture of what a contract is actually worth, why, and how confident we should be in that assessment. What ReMargin grows into will be further than what any of these tipster platforms have thought to go - the roadmap explains it a bit, but there's more to the vision than what's ever been created.

The equity conversation is open. Let's talk.

Contact: Pfinan2004@gmail.com

---

ReMargin V1 — built May 2026