from espn_api.football import League
import awards as awds
import bisect

# Stores tuples of weekly scores and teams, sorted min to max, to allow calculation of median win/loss
class Week:
    def __init__(self, week_num:int):
        self.week_num = week_num
        self.scores = []

# Increments cumulative award totals based on player's position and/or lineup slot
def player_process(team, player):
    role = player.position
    if role == 'BE':
        pass
    else:
        cumu_awards[role].teams[team_idx[team.team_id]] += player.points

    if flex and role == 'TE' and (player.lineupSlot == 'RB/WR/TE' or player.lineupSlot == 'WR/TE'):
        cumu_awards['FLEX'].teams[team_idx[team.team_id]] += 1

with open("league_id.txt") as f:
    league_id = int(f.readline().split("=")[-1].strip())
    year = int(f.readline().split("=")[-1].strip())
    espn_s2 = f.readline().split("=")[-1].strip()
    swid = f.readline().split("=")[-1].strip()
    median = bool(f.readline().split("=")[-1].strip())

league = League(league_id, year, espn_s2, swid)

# Collects settings which affect types of awards initiated
league_size = len(league.teams)
flex = league.settings.position_slot_counts['WR/TE'] > 0 or league.settings.position_slot_counts['RB/WR/TE'] > 0
dst = league.settings.position_slot_counts['D/ST'] > 0
kick = league.settings.position_slot_counts['K'] > 0

cumu_awards = awds.cumu_initialize(league_size, median, flex, dst, kick)
one_time_awards = awds.one_time_initialize(league_size)

# Transforms league team IDs into list indicies, used to efficiently store cumulative award totals
team_idx = {}
for idx, team in enumerate(league.teams):
    team_idx[team.team_id] = idx

weeks = []
for i in range(league.settings.reg_season_count):
    week_num = i + 1
    new_week = Week(week_num)
    weeks.append(new_week)
    for game in league.box_scores(week_num):
        for player in game.home_lineup:
            player_process(game.home_team, player)
        for player in game.away_lineup:
            player_process(game.away_team, player)
        # Uses insertion sort due to limited size of league
        bisect.insort(new_week.scores, (game.home_score, game.home_team))
        bisect.insort(new_week.scores, (game.away_score, game.away_team))

    cumu_awards['GWEN'].teams[team_idx[new_week.scores[int(len(new_week.scores) / 2)][1].team_id]] += 1
    cumu_awards['DAMAGE'].teams[team_idx[new_week.scores[int(len(new_week.scores) / 2) - 1][1].team_id]] += 1

# Prints awards to a txt file for easy porting to ESPN fantasy league homepage
filename = f"{year} {league.settings.name} Awards.txt"
with open(filename, 'w') as f:
    for award in cumu_awards:
        f.write(f"{award.name} Award \n Awarded to the manager {award.descript} \n {year} winner: {award.winner}, {award.score}")
    for award in one_time_awards:
        f.write(f"{award.name} Award \n Awarded to the manager {award.descript} \n {year} winner: {award.winner}, {award.score} (Week {award.week}) \n\n")