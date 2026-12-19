from espn_api.football import League
import award_init
import award_processing as awd_proc
import bisect

# Stores tuples of weekly scores and teams, sorted min to max, to allow calculation of median win/loss
class Week:
    def __init__(self, week_num:int):
        self.week_num = week_num
        self.scores = []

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

cumu_awards = award_init.cumu_initialize(league_size, median, flex, dst, kick)
one_time_awards = award_init.one_time_initialize(league_size)

# Transforms league team IDs into list indicies, used to efficiently store cumulative award totals
team_idx = {}
idx_to_name = {}
for idx, team in enumerate(league.teams):
    team_idx[team.team_id] = idx
    idx_to_name[idx] = team.owners[0]["firstName"] + " " + team.owners[0]["lastName"]

weeks = []
for i in range(league.settings.reg_season_count):
    week_num = i + 1
    new_week = Week(week_num)
    weeks.append(new_week)
    for game in league.box_scores(week_num):
        for player in game.home_lineup:
            awd_proc.player_process(cumu_awards, game.home_team, player, team_idx, flex)
        for player in game.away_lineup:
            awd_proc.player_process(cumu_awards, game.away_team, player, team_idx, flex)
        # Uses insertion sort due to limited size of league
        bisect.insort(new_week.scores, (game.home_score, game.home_team))
        bisect.insort(new_week.scores, (game.away_score, game.away_team))

    awd_proc.median_process(cumu_awards, league, new_week, i, team_idx, median)

    awd_proc.jaime_process(cumu_awards['JAIME'], league, weeks, i, team_idx, median)

awd_proc.rivers_process(cumu_awards['RIVERS'], league, team_idx)

# Prints awards to a txt file for easy porting to ESPN fantasy league homepage
filename = f"{year} {league.settings.name} Awards.txt"
with open(filename, 'w') as f:
    for award in cumu_awards.values():
        award.finalize()
        f.write(f"{award.name} Award \n Awarded to the manager {award.descript} \n {year} winner: {idx_to_name[award.winner]}, {award.score} \n\n")
    for award in one_time_awards.values():
        f.write(f"{award.name} Award \n Awarded to the manager {award.descript} \n {year} winner: {award.winner}, {award.score} (Week {award.week}) \n\n")