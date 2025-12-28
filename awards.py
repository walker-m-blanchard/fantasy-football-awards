#TODO
#Need to add ability for more than one team to win in different weeks
class ScoreAward:
    def __init__(self, team, score:float, week:int):
        self.team = team
        self.score = score
        self.week = week

def high_score(week_num, current_game, current_record):
    if current_game.away_score > current_record.score:
        current_record.score = current_game.away_score
        current_record.team = current_game.away_team
        current_record.week = week_num
    if current_game.home_score > current_record.score:
        current_record.score = current_game.home_score
        current_record.team = current_game.home_team
        current_record.week = week_num

def margin_victory(week_num, current_game, high_current_record, low_current_record):
    mov = round(abs(current_game.away_score - current_game.home_score), 2)
    if mov > high_current_record.score:
        if current_game.away_score > current_game.home_score:
            high_current_record.score = mov
            high_current_record.team = current_game.away_team
            high_current_record.week = week_num
        elif current_game.home_score > current_game.away_score:
            high_current_record.score = mov
            high_current_record.team = current_game.home_team
            high_current_record.week = week_num
    if mov < low_current_record.score:
        if current_game.away_score < current_game.home_score:
            low_current_record.score = mov
            low_current_record.team = current_game.away_team
            low_current_record.week = week_num
        elif current_game.home_score < current_game.away_score:
            low_current_record.score = mov
            low_current_record.team = current_game.home_team
            low_current_record.week = week_num