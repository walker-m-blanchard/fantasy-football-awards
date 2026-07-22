from espn_api.football import League
import awards as awds

class Week:
    def __init__(self, week_num:int):
        self.week_num = week_num
        self.games = []

def player_process(team, player):
    role = player.position
    if role == 'BE':
        pass
    else:
        cumu_awards[role].teams[team_idx[team.team_id]] += player.points

    if player.lineupSlot == 'RB/WR/TE' and role == 'TE':
        cumu_awards['FLEX'].teams[team_idx[team.team_id]] += 1

with open("league_id.txt") as f:
    league_id = int(f.readline().split("=")[-1].strip())
    year = int(f.readline().split("=")[-1].strip())
    espn_s2 = f.readline().split("=")[-1].strip()
    swid = f.readline().split("=")[-1].strip()

league = League(league_id, year, espn_s2, swid)
league_size = len(league.teams)

cumu_awards = awds.cumu_initialize(league_size)
one_time_awards = awds.one_time_initialize(league_size)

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
        new_week.games.append(game)

for i in range(len(weeks)):
    for game in weeks[i].games:
        week_num = i + 1
        pass

filename = f"{year} {league.settings.name} Awards.txt"
with open(filename, 'w') as f:
    for award in cumu_awards:
        f.write(f"{award.name} Award \n Awarded to the manager {award.descript} \n {year} winner: {award.winner}, {award.score}")
    for award in one_time_awards:
        f.write(f"{award.name} Award \n Awarded to the manager {award.descript} \n {year} winner: {award.winner}, {award.score} (Week {award.week}) \n\n")