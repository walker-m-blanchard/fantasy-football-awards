from award_init import CumuAward

def player_process(cumu_awards: dict, team, player, team_idx: dict, flex: bool = False):
    """Increments cumulative award totals based on a player's position and lineup slot."""
    role = player.position
    if role != "BE" and role in cumu_awards:
        cumu_awards[role].teams[team_idx[team.team_id]] += player.points

    if flex and role == "TE" and player.lineupSlot in ("RB/WR/TE", "WR/TE"):
        cumu_awards["FLEX"].teams[team_idx[team.team_id]] += 1

def median_process(cumu_awards: dict, league, week, week_index: int, team_idx: dict, median: bool = True):
    """Updates GWEN, DAMAGE, MIRROR, and CAT awards from a week's sorted scores."""
    if not median or not week.scores:
        return

    half = len(week.scores) // 2
    med_win_team_idx = team_idx[week.scores[half][1].team_id]
    med_loss_team_idx = team_idx[week.scores[half - 1][1].team_id]

    cumu_awards["GWEN"].teams[med_win_team_idx] += 1
    cumu_awards["DAMAGE"].teams[med_loss_team_idx] += 1

    if league.teams[med_win_team_idx].outcomes[week_index] == "L":
        cumu_awards["MIRROR"].teams[med_win_team_idx] += 1
    if league.teams[med_loss_team_idx].outcomes[week_index] == "W":
        cumu_awards["CAT"].teams[med_loss_team_idx] += 1

def _division_win_pct(team_data: dict) -> float:
    wins = 0.0
    games = 0
    for opp, outcome in zip(team_data["schedule"], team_data["outcomes"]):
        if opp.team_id == team_data["team_id"]: # Is this necessary?
            continue
        if opp.division_id == team_data["division_id"]:
            if outcome == "W":
                wins += 1.0
            elif outcome == "T":
                wins += 0.5
            if outcome in ("W", "L", "T"):
                games += 1
    return wins / games if games > 0 else 0.0

def _h2h_wins(team_data: dict, tied_teams: list) -> float:
    if len(tied_teams) < 2:
        return 0.0
    tied_ids = {td["team_id"] for td in tied_teams}
    counts = {tid: {oid: 0 for oid in tied_ids if oid != tid} for tid in tied_ids}
    wins_by_team = {tid: 0.0 for tid in tied_ids}

    for td in tied_teams:
        tid = td["team_id"]
        for opp, outcome in zip(td["schedule"], td["outcomes"]):
            oid = opp.team_id
            if oid not in counts[tid]:
                continue
            if outcome == "W":
                wins_by_team[tid] += 1.0
            elif outcome == "T":
                wins_by_team[tid] += 0.5
            if outcome in ("W", "L", "T"):
                counts[tid][oid] += 1

    if len(tied_teams) > 2:
        pair_games = {cnt for opp_counts in counts.values() for cnt in opp_counts.values()}
        if len(pair_games) != 1:
            return 0.0
    return wins_by_team[team_data["team_id"]]

def _sort_standings(team_data_list: list, tiebreakers: list) -> list:
    if not tiebreakers or len(team_data_list) <= 1:
        return team_data_list

    key_name, key_fn = tiebreakers[0]
    for td in team_data_list:
        td[key_name] = key_fn(td, team_data_list)

    sorted_list = sorted(team_data_list, key=lambda x: x[key_name], reverse=True)
    result = []
    idx = 0
    while idx < len(sorted_list):
        val = sorted_list[idx][key_name]
        end = idx + 1
        while end < len(sorted_list) and sorted_list[end][key_name] == val:
            end += 1
        result.extend(_sort_standings(sorted_list[idx:end], tiebreakers[1:]))
        idx = end
    return result

def _weekly_standings(league, weeks: list, week_index: int, median: bool) -> list:
    """Computes league standings through the first `week_index` weeks."""
    median_wins = {team.team_id: 0 for team in league.teams}
    median_losses = {team.team_id: 0 for team in league.teams}
    if median:
        for week in weeks[:week_index]:
            half = len(week.scores) // 2
            for _, team in week.scores[half:]:
                median_wins[team.team_id] += 1
            for _, team in week.scores[:half]:
                median_losses[team.team_id] += 1

    team_data_list = []
    for team in league.teams:
        outcomes = team.outcomes[:week_index]
        wins = sum(1 for o in outcomes if o == "W") + median_wins[team.team_id]
        losses = sum(1 for o in outcomes if o == "L") + median_losses[team.team_id]
        ties = sum(1 for o in outcomes if o == "T")
        games = wins + losses + ties
        win_pct = (wins + 0.5 * ties) / games if games > 0 else 0.0
        points_for = round(sum(team.scores[:week_index]), 2)
        points_against = round(sum(
            team.schedule[w].scores[w] for w in range(week_index) if team.schedule[w] != team # Is this necessary?
        ), 2)
        team_data_list.append({
            "team": team,
            "team_id": team.team_id,
            "division_id": team.division_id,
            "win_pct": win_pct,
            "points_for": points_for,
            "points_against": points_against,
            "schedule": team.schedule[:week_index],
            "outcomes": outcomes,
        })

    tie_rule = getattr(league.settings, "playoff_seed_tie_rule", "TOTAL_POINTS_SCORED")
    win_pct_tb = ("win_pct", lambda td, _: td["win_pct"])
    pf_tb = ("points_for", lambda td, _: td["points_for"])
    h2h_tb = ("h2h_wins", lambda td, tied: _h2h_wins(td, tied))
    div_tb = ("division_record", lambda td, _: _division_win_pct(td))
    pa_tb = ("points_against", lambda td, _: td["points_against"])

    if tie_rule == "H2H_RECORD":
        tiebreakers = [win_pct_tb, h2h_tb, pf_tb, div_tb, pa_tb]
    elif tie_rule == "INTRA_DIVISION_RECORD":
        tiebreakers = [win_pct_tb, div_tb, h2h_tb, pf_tb, pa_tb]
    else:
        tiebreakers = [win_pct_tb, pf_tb, h2h_tb, div_tb, pa_tb]

    division_map = getattr(league.settings, "division_map", {})
    if len(division_map) > 1:
        division_winners = []
        remaining = list(team_data_list)
        for div_id in division_map:
            div_teams = [td for td in remaining if td["division_id"] == div_id]
            if div_teams:
                winner = _sort_standings(div_teams, tiebreakers)[0]
                division_winners.append(winner)
                remaining.remove(winner)
        ordered = _sort_standings(division_winners, tiebreakers) + _sort_standings(remaining, tiebreakers)
    else:
        ordered = _sort_standings(team_data_list, tiebreakers)

    return [td["team"] for td in ordered]

def jaime_process(award: CumuAward, league, weeks: list, week_index: int, team_idx: dict, median: bool = False):
    """Updates the JAIME (Kingslayer) award for matchups starting in Week 4."""
    if week_index < 3:
        return

    standings = _weekly_standings(league, weeks, week_index, median)
    if not standings:
        return

    king = standings[0]
    if king.outcomes[week_index] == "L":
        opponent = king.schedule[week_index]
        if opponent != king:
            award.teams[team_idx[opponent.team_id]] += 1

def rivers_process(award: CumuAward, league, team_idx: dict):
    """Updates the RIVERS (2010 Chargers) award for teams that missed the playoffs."""
    playoff_teams = getattr(league.settings, "playoff_team_count", 0)
    if playoff_teams <= 0:
        return

    for team in league.teams:
        if (team.standing or 0) > playoff_teams:
            award.teams[team_idx[team.team_id]] = team.points_for
