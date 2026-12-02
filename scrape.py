import re
from collections import defaultdict
import requests
from bs4 import BeautifulSoup
import time
import json

data = []

#To get all the players, their information including VORP from each draft year
def get_all_players(start_year = 1950, end_year = 2026, pick_limit = 300):
    years = []

    #For each year
    for year in range(start_year, end_year):
        #Respecting Basketball Reference's rate limits
        time.sleep(5)
        response = requests.get(f"https://www.basketball-reference.com/draft/NBA_{year}.html")

        response.encoding = 'utf-8'

        soup = BeautifulSoup(response.text, 'html.parser')
        table = soup.find('table', id='stats')

        #In case the URL doesn't work or you've been rate limited
        if not table:
            print(f"Could not find table for year {year}")
            continue

        #Get every table's row
        rows = table.find('tbody').find_all('tr')

        picks = []
        for row in rows:
            #Skip header rows
            if 'thead' in row.get('class', []):
                continue

            #Get data from each row
            pick_cell = row.find('td', {'data-stat': 'pick_overall'})
            player_cell = row.find('td', {'data-stat': 'player'})
            vorp_cell = row.find('td', {'data-stat': 'vorp'})

            #If there is a player name and pick number, get data and append data list
            if pick_cell and player_cell:
                player_name = player_cell.get_text(strip=True)
                picks.append(player_name)
                vorp = vorp_cell.get_text(strip=True)

                pick_text = pick_cell.get_text(strip=True)
                print(f"Row value found: '{pick_text}'")

                if pick_text.isdigit() and int(pick_text) < pick_limit:
                    data.append({
                        "year": year,
                        "pick": pick_text,
                        "name": player_name,
                        "vorp": vorp
                    })

        #Print for each year
        print(f"YEAR: {year} - Scraped {len(picks)} players.")
        years.append(picks)

    #Save to a JSON file, utf-8 and ensure_ascii to make sure special characters and accents load
    with open("all_teams.json", "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)
        print("Successfully saved data")


#Get each draftee and the team they ended up upon after draft day
def parse_draftee_cell(raw_text, default_team):
    cleaned = " ".join(raw_text.split())
    name = re.split(r"\s*[(\↳]", cleaned)[0].strip()

    #Get the final team by locating the final arrow and getting the 3 characters after it
    if "↳" in cleaned:
        after_last_arrow = cleaned.split("↳")[-1]
        matches = re.findall(r"[A-Z]{2,4}", after_last_arrow)
        final_team = matches[-1] if matches else default_team
    else:
        final_team = default_team

    return name, final_team

#Get each team's draftees saved as a json
def team_draftees():
    #Get each team name as used by Basketball Reference
    teams = ["ATL", "BOS", "NJN", "CHA", "CHI", "CLE", "DAL", "DEN", "DET", "GSW", "HOU", "IND", "LAC", "LAL", "MEM", "MIA", "MIL", "MIN", "NOH", "NYK", "OKC", "ORL", "PHI", "PHO", "POR", "SAC", "SAS", "TOR", "UTA", "WAS"]

    #Automatically creates an empty list whenever a new team key is accessed
    draft_data = defaultdict(list)

    for team in teams:
        #respecting Basketball Reference rate limiting
        time.sleep(5)

        print(f"Scraping team {team}")

        response = requests.get(f"https://www.basketball-reference.com/teams/{team}/draft.html")

        response.encoding = "utf-8"

        soup = BeautifulSoup(response.text, "html.parser")
        table = soup.find("table", id="draft")

        #If the draft site can't be loaded
        if not table:
            print(f"Could not find table for team {team}")
            continue

        #Find each row
        rows = table.find("tbody").find_all("tr")

        for row in rows:

            #get player name and if there is one, get name and team using the parser function
            player_cell = row.find("td", {"data-stat": "player"})
            if player_cell is not None:
                player_name, drafted_team = parse_draftee_cell(player_cell.get_text(strip=True), team)

                #Get year and pick
                year_cell = row.find("th", {"data-stat": "year_id"})
                pick_cell = row.find("td", {"data-stat": "pick_overall"})

                #Give the player all necessary info
                player_info = {
                    "name": player_name,
                    "year": year_cell.get_text(strip=True) if year_cell else None,
                    "pick_overall": pick_cell.get_text(strip=True) if pick_cell else None,
                }

                #put player into the team's list, this way avoiding putting Luka Dončić in Hawks picks for example
                draft_data[drafted_team].append(player_info)

    #Save to json with correct encoding
    with open("nba_draftees.json", "w", encoding="utf-8") as f:
        json.dump(draft_data, f, indent=2, ensure_ascii=False)

    return draft_data

#Call with specific years and number of picks to be considered (Leave blank for all or set to 60 if you want an fair analysis of longer time period
get_all_players(2002, 2026)

team_draftees()