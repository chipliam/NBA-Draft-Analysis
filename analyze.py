from collections import defaultdict
import json
import matplotlib.pyplot as plt
import numpy as np
import statistics

#Each team has aliases that are used as the previous names of a team, this list dictates what those old teams should be referred to as to make sure all picks are counted to their associated team
TEAM_ALIASES = {
    # Sacramento Kings
    "KCK": "SAC",
    "KCO": "SAC",
    "CIN": "SAC",
    "ROC": "SAC",
    # Brooklyn / New Jersey Nets
    "BRK": "NJN",
    "NYA": "NJN",
    "NJA": "NJN",
    # New Orleans Pelicans / Hornets
    "NOP": "NOH",
    "NOK": "NOH",
    # Oklahoma City Thunder
    "SEA": "OKC",
    # Memphis Grizzlies
    "VAN": "MEM",
    # Los Angeles Clippers
    "SDC": "LAC",
    "BUF": "LAC",
    # Washington Wizards
    "WSB": "WAS",
    "CAP": "WAS",
    "BAL": "WAS",
    "CHZ": "WAS",
    "CHP": "WAS",
    # Golden State Warriors
    "SFW": "GSW",
    "PHW": "GSW",
    # Atlanta Hawks
    "STL": "ATL",
    "MLH": "ATL",
    "TRI": "ATL",
    # Utah Jazz
    "NOJ": "UTA",
    # Houston Rockets
    "SDR": "HOU",
    # Los Angeles Lakers
    "MNL": "LAL",
    # Detroit Pistons
    "FTW": "DET",
    # Philadelphia 76ers
    "SYR": "PHI",
    # Charlotte Hornets / Bobcats
    "CHH": "CHA",
    "CHO": "CHA",
    # Phoenix Suns
    "PHX": "PHO",
    #Denver Nuggets
    "DNA": "DEN",
    "DNR": "DEN",
    #Indiana Pacers
    "INA": "IND",
    #St. Louis Spirits
    "CAR": "SSL",
    #San Antonio Spurs
    "DLC": "SAS"
}

#Get the z-scores of each player from the json file for all draft picks
def z_scores(outstanding_threshold = 5):
    #Choose which file to read from given the parameters in scrape.py
    with open("all_teams.json", "r", encoding="utf-8") as file:
        data = json.load(file)

    #Group players with a vorp by draft year, since we are using VORP, it is advisable to only use players draft in 1973 and beyond (or 1976 since the merger) because that is when VORP started
    draft_classes = defaultdict(list)

    #For each player, if they have a vorp, save them to the applicable list of draft years' players
    for player in data:
        vorp_str = player.get("vorp", "").strip()
        if vorp_str != "":
            player["vorp_float"] = float(vorp_str)
            draft_classes[player["year"]].append(player)

    #Get the most outstanding players
    most_outstanding = []

    # 2. Calculate z-scores for each draft class
    for year, players in sorted(draft_classes.items()):
        vorps = [p["vorp_float"] for p in players]

        if len(vorps) < 2:
            continue

        class_avg = statistics.mean(vorps)
        class_stdev = statistics.stdev(vorps)

        for p in players:
            z_score = (p["vorp_float"] - class_avg) / class_stdev if class_stdev > 0 else 0
            p["z_score"] = z_score

            #Add to list if they are beyond the threshold of outstanding-ness
            if z_score > outstanding_threshold:
                most_outstanding.append(p)

    #Print the final list at the end
    print(f"Most Outstanding Players (>{outstanding_threshold} stdev)")

    # Optional: Sort by z_score descending (highest outlier first)
    most_outstanding.sort(key=lambda x: x["z_score"], reverse=True)

    for p in most_outstanding:
        print(
            f"{p['year']} | Pick {p['pick']:>3} | {p['name']:<22} | VORP: {p['vorp_float']:>5.1f} | Z-Score: +{p['z_score']:.2f}")
    return draft_classes

#Analyze the draft pick by how well they perform on average compared to the rest of the class
def draft_pick_analysis(draft_classes):

    #Get the average Z-Score for each pick number
    scores_by_pick = defaultdict(list)

    for players in draft_classes.values():
        for p in players:
            if "z_score" in p and p.get("pick") not in (None, ""):
                pick_num = int(p["pick"])
                scores_by_pick[pick_num].append(p["z_score"])

    #Print out each draft pick's average z-score
    print("\n=== Average Z-Score by Pick ===")
    for pick_num in sorted(scores_by_pick):
        scores = scores_by_pick[pick_num]
        avg_z = statistics.mean(scores)
        print(f"Pick {pick_num:>3} | Count: {len(scores):>2} | Avg Z-Score: {avg_z:>+6.2f}")

    #Print a scatter plot of each draft pick's average z-score to show how effective the specific players are at outdoing the average draft's player
    x = np.array(sorted(scores_by_pick))
    y = np.array([statistics.mean(scores_by_pick[pick]) for pick in x])

    #Linear trend line (degree 1)
    slope, intercept = np.polyfit(x, y, 1)
    y_linear = slope * x + intercept

    #Quadratic trend line (degree 2) to capture non-linear decay
    coeffs_quad = np.polyfit(x, y, 2)
    y_quad = np.polyval(coeffs_quad, x)

    plt.figure(figsize=(10, 5))
    plt.scatter(x, y, label="Avg Z-Score by Pick")

    #Zeros line to show when a pick is producing players on average worse than the stdev of the draft class
    plt.plot(x, np.zeros(len(scores_by_pick)), color="purple", linestyle="--", linewidth=2, label="Zero Line", )
    plt.plot(x,y_linear,color="orange", linewidth=2, label=f"Linear Trend ({slope:+.3f}x {intercept:+.2f})",)
    plt.plot(x,y_quad,color="green",linestyle="--", linewidth=2, label="Quadratic Trend",)


    plt.title("Average Z-Score by Draft Pick with Trend Lines")
    plt.xlabel("Pick Number")
    plt.ylabel("Average Z-Score")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()

#Provides an analysis of each team's performance in the draft, with a parameter for weighing each round importance on the draft grade, I chose a weight of half for second rounders since they usually turn into less desirable players
#Later round is defined but uses picks after 30 since this function is intended on being used for data after 2002 when all NBA teams are in the league and the draft has 30 players in the first round
def team_analysis(draft_classes, first_round_weight=1.0, later_round_weight=0.5):
    with open("nba_draftees.json", "r", encoding="utf-8") as file:
        data = json.load(file)

    #Lookup for a player's name and year drafted to get their z-score
    z_lookup = {}
    for year, players in draft_classes.items():
        for p in players:
            if "z_score" in p:
                key = (p["name"].strip().lower(), str(p["year"]).strip())
                z_lookup[key] = p["z_score"]

    #Store tuples of (z_score, weight) per team
    team_entries = defaultdict(list)
    noh_players = []

    #For each team, taking into account team aliases, get each player's data
    for raw_team, players in data.items():
        team = TEAM_ALIASES.get(raw_team.strip().upper(), raw_team.strip().upper())

        for player in players:
            raw_name = str(player.get("name", "")).strip()
            name = raw_name.lower()
            year = str(player.get("year", "")).strip()
            pick_str = str(player.get("pick_overall", "")).strip()
            key = (name, year)

            #I wanted a separate thing where you can see every draft pick by a team post-draft-day-trades, chose New Orleans cause they have picked the fewest players
            if team == "NOH":
                noh_players.append((year, pick_str, raw_name))

            if key in z_lookup:
                #Get pick number and the weight by that pick number, if no pick number exist, default to 1000 as can spot irregularities
                pick_num = int(pick_str) if pick_str.isdigit() else 1000
                weight = (first_round_weight if pick_num <= 30 else later_round_weight)

                #Skip 0-weight picks if we don't care about a round
                if weight > 0:
                    team_entries[team].append((z_lookup[key], weight))

    #Print every player assigned to specific team (New Orleans in my case)
    print(f"\n=== All Players Drafted/Credited to NOH ({len(noh_players)}) ===")
    for year, pick, raw_name in sorted(noh_players):
        pick_label = f"Pick {pick:>2}" if str(pick).strip() else "Pick ??"
        print(f"  {year} | {pick_label} | {raw_name}")

    #Create list of teams so we can sort by average z-score
    ranked_teams = []
    for team, entries in team_entries.items():
        weighted_sum = sum(z * w for z, w in entries)
        total_weight = sum(w for _, w in entries)
        weighted_avg_z = weighted_sum / total_weight if total_weight > 0 else 0.0

        r1_count = sum(1 for _, w in entries if w == first_round_weight)
        r2_count = len(entries) - r1_count

        ranked_teams.append({
            "team": team,
            "count": len(entries),
            "r1_count": r1_count,
            "r2_count": r2_count,
            "weighted_avg_z": weighted_avg_z,
        })

    ranked_teams.sort(key=lambda item: item["weighted_avg_z"], reverse=True)

    print(
      f"\n=== Team Performance (1st Rd Weight: {first_round_weight}, 2nd+ Rd"
      f" Weight: {later_round_weight}) ==="
    )
    for row in ranked_teams:
        print(
            f"{row['team']:<4} | Total: {row['count']:>3} (R1: {row['r1_count']:>2},"
            f" R2+: {row['r2_count']:>3}) | Weighted Avg Z:"
            f" {row['weighted_avg_z']:>+6.2f}"
        )

    return ranked_teams

classes = z_scores(5)

draft_pick_analysis(classes)

team_analysis(classes, 1, 0.5)