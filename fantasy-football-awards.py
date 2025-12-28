import math

from espn_api.football import League
import sys
import awards

class ScheduleWeek:
    def __init__(self, week_number:int):
        self.week_number = week_number
        self.games = []

league_id = int(sys.argv[1])
year = int(sys.argv[2])
espn_s2 = sys.argv[3]
swid = sys.argv[4]

league = League(league_id, year, espn_s2, swid)

weeks = []
for i in range(league.settings.reg_season_count):
    week_num = i + 1
    new_week = ScheduleWeek(week_num)
    weeks.append(new_week)
    for game in league.box_scores(week_num):
        new_week.games.append(game)

gsot = awards.ScoreAward(None, 0, 0)
sshad = awards.ScoreAward(None, 0, 0)
hah = awards.ScoreAward(None, math.inf, 0)

for i in range(len(weeks)):
    for game in weeks[i].games:
        week_num = i + 1
        awards.high_score(week_num, game, gsot)
        awards.margin_victory(week_num, game, sshad, hah)

filename = str(year) + " " + league.settings.name + " Awards.txt"
with open(filename, 'w') as f:
    f.write("Greatest Show on Turf Award\nAwarded to the manager with the highest scoring week of the season\n"
            + str(year) + " winner: " + gsot.team.owners[0]["firstName"] + " " + gsot.team.owners[0]["lastName"] + ", "
            + str(gsot.score) + " (Week " + str(gsot.week) + ")\n\n")
    f.write("Stop! Stop! He's Already Dead! Award\nAwarded to the manager with the largest margin of victory during "
            "the season\n" + str(year) + " winner: " + sshad.team.owners[0]["firstName"] + " "
            + sshad.team.owners[0]["lastName"] + ", " + str(sshad.score) + " (Week " + str(sshad.week) + ")\n\n")
    f.write("Horseshoes and Hand Grenades Award\nAwarded to the manager with the smallest margin of defeat during "
            "the season\n" + str(year) + " winner: " + hah.team.owners[0]["firstName"] + " "
            + hah.team.owners[0]["lastName"] + ", " + str(hah.score) + " (Week " + str(hah.week) + ")\n\n")