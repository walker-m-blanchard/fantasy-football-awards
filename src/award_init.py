class Award:
    def __init__(self, name: str, descript: str):
        self.name = name
        self.descript = descript
        self.winner = None

# Awards based on a cumulative total of season statistics.
class CumuAward(Award):
    def __init__(self, size: int, name: str, descript: str):
        super().__init__(name, descript)
        self.teams = [0] * size
        self.score = 0

    def finalize(self):
        self.teams = [round(score, 2) for score in self.teams]
        self.score = max(self.teams)
        self.winner = self.teams.index(self.score)

# Awards based on the performance of a team during a single week.
class OneTimeAward(Award):
    def __init__(self, name: str, descript: str):
        super().__init__(name, descript)
        self.game = None
        self.week = None

def cumu_initialize(size: int, median: bool, flex: bool, dst: bool, kick: bool):
    awards = {"QB": CumuAward(size, "Airing It Out",
                                        "with the most points from the QB position during the season"),
              "RB": CumuAward(size, "Ground and Pound",
                                        "with the most points from the RB position during the season"),
              "WR": CumuAward(size, "Sticky Fingers",
                                        "with the most points from the WR position during the season"),
              "TE": CumuAward(size, "If It Quacks Like A Duck",
                                      "with the most points from the TE position during the season"),
              "JAIME": CumuAward(size, "Kingslayer",
                                 "who beat the most teams at #1 in the standings during the season (beginning Week 4)"),
              "RIVERS": CumuAward(size, "2010 Chargers",
                                  "with the most points scored but missed the playoffs"),
              # TODO Add awards
              "MEL": CumuAward(size, "Highlander",
                                "with the last undefeated matchup record"),
              "JOKER": CumuAward(size, "All A Part Of The Plan",
                                 "with the most points scored from drafted players"),
              "BEAR": CumuAward(size, "Improvise, Adapt, Overcome",
                                "with the most points scored from post-draft acquisition players"),
              "SHIP": CumuAward(size, "Ship of Theseus",
                                "with the least number of drafted players on their roster at the end of the regular season"),
              "DONUT": CumuAward(size, "Donut",
                                 "who had the most players put up a zero or less during the season (inactive players or players on bye week do not count)"),
              "KID": CumuAward(size, "But I Was Supposed To Win",
                               "who lost the most matchups they were projected to win"),
              "AQI": CumuAward(size, "Wheeling and Dealing",
                               "with the most roster moves during the regular season"),
              "WAIVER": CumuAward(size, "Never Waivered",
                                  "with the fewest roster moves to make the playoffs"),
              "TRADE": CumuAward(size, "Day Trader",
                                 "who made the most trades during the season"),
              "DJT": CumuAward(size, "Donald J. Trump NAFTA Award",
                               "with the worst trade deal in the history of trade deals, maybe ever.")}

    # Awards below have been added
    if median:
        awards.update({"GWEN": CumuAward(size, "Never Doubted It For A Second",
                          "with the most weeks of receiving the final median win"),
                       "DAMAGE": CumuAward(size, "Emotional Damage",
                            "with the most weeks of receiving the first median loss"),
                       "MIRROR": CumuAward(size, "Broken Mirror",
                            "with the most matchup losses when having a median win"),
                       "CAT": CumuAward(size, "Nine Lives",
                         "with the most matchup wins when having a median loss")})
    if flex:
        awards.update({"FLEX": CumuAward(size, "Weird Flex But Okay",
                                      "who started the most TE in the flex position during the season")})
    if dst:
        awards.update({"D/ST": CumuAward(size, "Waterboy",
                                          "with the most points from the DEF position during the season")})
    if kick:
        awards.update({"K": CumuAward(size, "Laces Out",
                                      "with the most points from the K position during the season")})
    return awards

def one_time_initialize(size: int):
    awards = {}
    return awards
