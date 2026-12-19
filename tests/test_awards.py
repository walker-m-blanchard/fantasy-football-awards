import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import award_init
import award_processing as awd_proc


class MockPlayer:
    def __init__(self, position, points, lineup_slot=None):
        self.position = position
        self.points = points
        self.lineupSlot = lineup_slot or position


class MockTeam:
    def __init__(self, team_id, outcomes=None, division_id=0, standing=0, points_for=0.0):
        self.team_id = team_id
        self.division_id = division_id
        self.standing = standing
        self.points_for = points_for
        self.outcomes = outcomes if outcomes is not None else []
        self.scores = []
        self.schedule = []


class MockWeek:
    def __init__(self, scores):
        self.scores = sorted(scores, key=lambda x: x[0])


class MockSettings:
    def __init__(self, tie_rule="TOTAL_POINTS_SCORED", division_map=None, playoff_team_count=0):
        self.playoff_seed_tie_rule = tie_rule
        self.division_map = division_map or {}
        self.playoff_team_count = playoff_team_count


class MockLeague:
    def __init__(self, teams, settings=None):
        self.teams = teams
        self.settings = settings or MockSettings()


def build_league(weekly_games, tie_rule="TOTAL_POINTS_SCORED", division_map=None, divs=None):
    divs = divs or [0, 0, 0, 0]
    teams = [MockTeam(i + 1, division_id=divs[i]) for i in range(4)]
    team_idx = {t.team_id: idx for idx, t in enumerate(teams)}
    weeks = []
    for games in weekly_games:
        scores = []
        for wt_idx, w_score, lt_idx, l_score in games:
            wt, lt = teams[wt_idx], teams[lt_idx]
            wt.outcomes.append("W")
            wt.scores.append(w_score)
            wt.schedule.append(lt)
            lt.outcomes.append("L")
            lt.scores.append(l_score)
            lt.schedule.append(wt)
            scores.extend([(w_score, wt), (l_score, lt)])
        weeks.append(MockWeek(scores))
    return MockLeague(teams, MockSettings(tie_rule, division_map)), weeks, team_idx


class TestPositionalAndFlexAwards(unittest.TestCase):
    def setUp(self):
        self.teams = [MockTeam(101), MockTeam(202), MockTeam(303)]
        self.team_idx = {t.team_id: idx for idx, t in enumerate(self.teams)}

    def test_optional_keys_initialized_by_flags(self):
        minimal = award_init.cumu_initialize(3, median=False, flex=False, dst=False, kick=False)
        for key in ("QB", "RB", "WR", "TE"):
            self.assertIn(key, minimal)
        for key in ("FLEX", "D/ST", "K", "GWEN", "DAMAGE", "MIRROR", "CAT"):
            self.assertNotIn(key, minimal)

        full = award_init.cumu_initialize(3, median=True, flex=True, dst=True, kick=True)
        for key in ("QB", "RB", "WR", "TE", "FLEX", "D/ST", "K", "GWEN", "DAMAGE", "MIRROR", "CAT"):
            self.assertIn(key, full)

    def test_qb_rb_wr_te_dst_k_points_and_winner(self):
        cumu = award_init.cumu_initialize(3, median=False, flex=False, dst=True, kick=True)
        lineups = {
            0: [
                MockPlayer("QB", 25.5),
                MockPlayer("RB", 18.0),
                MockPlayer("RB", 12.0),
                MockPlayer("WR", 22.0),
                MockPlayer("TE", 9.5),
                MockPlayer("D/ST", 14.0),
                MockPlayer("K", 8.0),
                MockPlayer("BE", 30.0),
            ],
            1: [
                MockPlayer("QB", 31.0),
                MockPlayer("RB", 10.0),
                MockPlayer("WR", 28.0),
                MockPlayer("TE", 15.0),
                MockPlayer("D/ST", 6.0),
                MockPlayer("K", 13.0),
            ],
            2: [
                MockPlayer("QB", 19.0),
                MockPlayer("RB", 35.0),
                MockPlayer("WR", 14.0),
                MockPlayer("TE", 11.0),
                MockPlayer("D/ST", 17.5),
                MockPlayer("K", 9.0),
            ],
        }
        for idx, players in lineups.items():
            for player in players:
                awd_proc.player_process(cumu, self.teams[idx], player, self.team_idx, flex=False)

        expected = {
            "QB": ([25.5, 31.0, 19.0], 1, 31.0),
            "RB": ([30.0, 10.0, 35.0], 2, 35.0),
            "WR": ([22.0, 28.0, 14.0], 1, 28.0),
            "TE": ([9.5, 15.0, 11.0], 1, 15.0),
            "D/ST": ([14.0, 6.0, 17.5], 2, 17.5),
            "K": ([8.0, 13.0, 9.0], 1, 13.0),
        }
        for key, (totals, winner, score) in expected.items():
            cumu[key].finalize()
            self.assertEqual(cumu[key].teams, totals)
            self.assertEqual(cumu[key].winner, winner)
            self.assertEqual(cumu[key].score, score)

    def test_disabled_dst_and_k_safely_ignored(self):
        cumu = award_init.cumu_initialize(3, median=False, flex=False, dst=False, kick=False)
        awd_proc.player_process(cumu, self.teams[0], MockPlayer("D/ST", 12.0), self.team_idx, flex=False)
        awd_proc.player_process(cumu, self.teams[1], MockPlayer("K", 10.0), self.team_idx, flex=False)
        self.assertNotIn("D/ST", cumu)
        self.assertNotIn("K", cumu)

    def test_flex_counts_only_te_in_flex_slots(self):
        cumu = award_init.cumu_initialize(3, median=False, flex=True, dst=False, kick=False)
        # Team 0: TE in RB/WR/TE (+1), TE in WR/TE (+1), TE in TE (0), RB/WR in flex (0)
        t0_players = [
            MockPlayer("TE", 10.0, "RB/WR/TE"),
            MockPlayer("TE", 8.0, "WR/TE"),
            MockPlayer("TE", 12.0, "TE"),
            MockPlayer("RB", 15.0, "RB/WR/TE"),
            MockPlayer("WR", 14.0, "WR/TE"),
        ]
        t1_players = [MockPlayer("TE", 6.0, "WR/TE")]
        t2_players = [MockPlayer("TE", 9.0, "BE")]

        for player in t0_players:
            awd_proc.player_process(cumu, self.teams[0], player, self.team_idx, flex=True)
        for player in t1_players:
            awd_proc.player_process(cumu, self.teams[1], player, self.team_idx, flex=True)
        for player in t2_players:
            awd_proc.player_process(cumu, self.teams[2], player, self.team_idx, flex=True)

        cumu["FLEX"].finalize()
        self.assertEqual(cumu["FLEX"].teams, [2, 1, 0])
        self.assertEqual(cumu["FLEX"].winner, 0)
        self.assertEqual(cumu["FLEX"].score, 2)
        self.assertEqual(cumu["TE"].teams, [30.0, 6.0, 9.0])

    def test_flex_disabled_does_not_count(self):
        cumu = award_init.cumu_initialize(3, median=False, flex=False, dst=False, kick=False)
        awd_proc.player_process(cumu, self.teams[0], MockPlayer("TE", 11.0, "RB/WR/TE"), self.team_idx, flex=False)
        self.assertNotIn("FLEX", cumu)
        self.assertEqual(cumu["TE"].teams, [11.0, 0, 0])

    def test_player_points_round_to_two_decimals(self):
        cumu = award_init.cumu_initialize(3, median=False, flex=False, dst=False, kick=False)
        for pts in (100.1, 200.2, 233.64):
            awd_proc.player_process(cumu, self.teams[0], MockPlayer("QB", pts), self.team_idx, flex=False)
        cumu["QB"].finalize()
        self.assertEqual(cumu["QB"].teams[0], 533.94)
        self.assertEqual(cumu["QB"].score, 533.94)


class TestMedianAwards(unittest.TestCase):
    def setUp(self):
        self.teams = [
            MockTeam(1, ["L", "W", "L"]),
            MockTeam(2, ["W", "L", "W"]),
            MockTeam(3, ["W", "L", "W"]),
            MockTeam(4, ["L", "W", "L"]),
        ]
        self.team_idx = {t.team_id: idx for idx, t in enumerate(self.teams)}
        self.league = MockLeague(self.teams)

    def test_gwen_damage_mirror_cat(self):
        cumu = award_init.cumu_initialize(4, median=True, flex=False, dst=False, kick=False)
        weeks = [
            MockWeek([(80, self.teams[3]), (100, self.teams[1]), (110, self.teams[0]), (130, self.teams[2])]),
            MockWeek([(75, self.teams[2]), (95, self.teams[0]), (105, self.teams[3]), (120, self.teams[1])]),
            MockWeek([(85, self.teams[3]), (102, self.teams[1]), (115, self.teams[0]), (125, self.teams[2])]),
        ]
        for week_idx, week in enumerate(weeks):
            awd_proc.median_process(cumu, self.league, week, week_idx, self.team_idx, median=True)

        self.assertEqual(cumu["GWEN"].teams, [2, 0, 0, 1])
        self.assertEqual(cumu["DAMAGE"].teams, [1, 2, 0, 0])
        self.assertEqual(cumu["MIRROR"].teams, [2, 0, 0, 0])
        self.assertEqual(cumu["CAT"].teams, [1, 2, 0, 0])

        cumu["GWEN"].finalize()
        cumu["DAMAGE"].finalize()
        cumu["MIRROR"].finalize()
        cumu["CAT"].finalize()

        self.assertEqual((cumu["GWEN"].winner, cumu["GWEN"].score), (0, 2))
        self.assertEqual((cumu["DAMAGE"].winner, cumu["DAMAGE"].score), (1, 2))
        self.assertEqual((cumu["MIRROR"].winner, cumu["MIRROR"].score), (0, 2))
        self.assertEqual((cumu["CAT"].winner, cumu["CAT"].score), (1, 2))

    def test_no_mirror_or_cat_when_outcomes_match_median(self):
        teams = [
            MockTeam(1, ["L"]),
            MockTeam(2, ["L"]),
            MockTeam(3, ["W"]),
            MockTeam(4, ["W"]),
        ]
        tidx = {t.team_id: idx for idx, t in enumerate(teams)}
        league = MockLeague(teams)
        cumu = award_init.cumu_initialize(4, median=True, flex=False, dst=False, kick=False)
        week = MockWeek([(70, teams[0]), (90, teams[1]), (110, teams[2]), (130, teams[3])])

        awd_proc.median_process(cumu, league, week, 0, tidx, median=True)
        self.assertEqual(cumu["GWEN"].teams, [0, 0, 1, 0])
        self.assertEqual(cumu["DAMAGE"].teams, [0, 1, 0, 0])
        self.assertEqual(cumu["MIRROR"].teams, [0, 0, 0, 0])
        self.assertEqual(cumu["CAT"].teams, [0, 0, 0, 0])

    def test_median_disabled_is_noop(self):
        cumu = award_init.cumu_initialize(4, median=False, flex=False, dst=False, kick=False)
        week = MockWeek([(80, self.teams[3]), (100, self.teams[1]), (110, self.teams[0]), (130, self.teams[2])])
        awd_proc.median_process(cumu, self.league, week, 0, self.team_idx, median=False)
        self.assertNotIn("GWEN", cumu)


class TestJaimeAward(unittest.TestCase):
    def test_standard(self):
        # W1-W3: t1, t2, t3 all 2-1; t1 has highest PF (340) -> #1 entering W4
        # W4: t4 beats t1 -> t4 gets 1; entering W5 t2 is 3-1 -> #1
        # W5: t3 beats t2 -> t3 gets 1
        weekly_games = [
            [(0, 120, 1, 100), (2, 110, 3, 90)],
            [(2, 115, 0, 95), (1, 130, 3, 105)],
            [(1, 100, 2, 80), (0, 125, 3, 90)],
            [(3, 140, 0, 100), (1, 110, 2, 90)],
            [(2, 150, 1, 100), (0, 120, 3, 110)],
        ]
        league, weeks, tidx = build_league(weekly_games)
        cumu = award_init.cumu_initialize(4, False, False, False, False)
        for i in range(5):
            awd_proc.jaime_process(cumu["JAIME"], league, weeks, i, tidx, False)
        self.assertEqual(cumu["JAIME"].teams, [0, 0, 1, 1])

    def test_median_changes_leader(self):
        # t1 goes 3-0 H2H but bottom half all 3 weeks (3-3 overall)
        # t3 goes 2-1 H2H and top half weeks 2-3 (4-2 overall -> #1 with median)
        # W4: t4 beats t3, t1 beats t2
        weekly_games = [
            [(0, 90, 2, 80), (1, 130, 3, 120)],
            [(0, 95, 3, 85), (2, 140, 1, 125)],
            [(0, 92, 1, 91), (2, 130, 3, 120)],
            [(0, 110, 1, 100), (3, 120, 2, 105)],
        ]
        league, weeks, tidx = build_league(weekly_games)
        c_nomed = award_init.cumu_initialize(4, False, False, False, False)
        c_med = award_init.cumu_initialize(4, True, False, False, False)
        for i in range(4):
            awd_proc.jaime_process(c_nomed["JAIME"], league, weeks, i, tidx, False)
            awd_proc.jaime_process(c_med["JAIME"], league, weeks, i, tidx, True)
        self.assertEqual(c_nomed["JAIME"].teams, [0, 0, 0, 0])
        self.assertEqual(c_med["JAIME"].teams, [0, 0, 0, 1])

    def test_h2h_tiebreaker(self):
        # t1 and t2 both 2-1 after W3; t1 has higher PF, but t2 beat t1 in W1
        # With H2H_RECORD tiebreaker, t2 is #1 entering W4; t4 beats t2 in W4
        weekly_games = [
            [(1, 100, 0, 90), (3, 80, 2, 70)],
            [(0, 150, 2, 80), (1, 100, 3, 70)],
            [(0, 150, 3, 80), (2, 110, 1, 100)],
            [(0, 120, 2, 90), (3, 115, 1, 100)],
        ]
        league, weeks, tidx = build_league(weekly_games, tie_rule="H2H_RECORD")
        cumu = award_init.cumu_initialize(4, False, False, False, False)
        for i in range(4):
            awd_proc.jaime_process(cumu["JAIME"], league, weeks, i, tidx, False)
        self.assertEqual(cumu["JAIME"].teams, [0, 0, 0, 1])

    def test_divisions_and_undecided(self):
        # Div 0: t1, t2; Div 1: t3, t4. t1(2-1, 340PF) vs t3(2-1, 305PF) -> t1 #1
        weekly_games = [
            [(0, 120, 1, 100), (2, 110, 3, 90)],
            [(2, 115, 0, 95), (1, 130, 3, 105)],
            [(1, 100, 2, 80), (0, 125, 3, 90)],
            [(3, 140, 0, 100), (1, 110, 2, 90)],
        ]
        league, weeks, tidx = build_league(
            weekly_games,
            division_map={0: "East", 1: "West"},
            divs=[0, 0, 1, 1],
        )
        cumu = award_init.cumu_initialize(4, False, False, False, False)
        for i in range(4):
            awd_proc.jaime_process(cumu["JAIME"], league, weeks, i, tidx, False)
        self.assertEqual(cumu["JAIME"].teams, [0, 0, 0, 1])

        # Undecided week should not increment
        league.teams[0].outcomes[3] = "U"
        cumu2 = award_init.cumu_initialize(4, False, False, False, False)
        awd_proc.jaime_process(cumu2["JAIME"], league, weeks, 3, tidx, False)
        self.assertEqual(cumu2["JAIME"].teams, [0, 0, 0, 0])

    def test_before_week4_ignored(self):
        # Even if #1 after W1 or W2 loses in W2/W3, weeks 1-3 are not counted
        weekly_games = [
            [(0, 120, 1, 100), (2, 110, 3, 90)],
            [(1, 130, 0, 95), (2, 115, 3, 105)],
            [(3, 125, 2, 80), (0, 100, 1, 90)],
        ]
        league, weeks, tidx = build_league(weekly_games)
        cumu = award_init.cumu_initialize(4, False, False, False, False)
        for i in range(3):
            awd_proc.jaime_process(cumu["JAIME"], league, weeks, i, tidx, False)
        self.assertEqual(cumu["JAIME"].teams, [0, 0, 0, 0])


class TestRiversAward(unittest.TestCase):
    def test_highest_scoring_non_playoff_team_wins(self):
        teams = [
            MockTeam(10, standing=1, points_for=1650.5),
            MockTeam(20, standing=2, points_for=1410.0),
            MockTeam(30, standing=3, points_for=1525.75),
            MockTeam(40, standing=4, points_for=1320.25),
        ]
        tidx = {t.team_id: idx for idx, t in enumerate(teams)}
        league = MockLeague(teams, MockSettings(playoff_team_count=2))
        cumu = award_init.cumu_initialize(4, False, False, False, False)

        awd_proc.rivers_process(cumu["RIVERS"], league, tidx)
        cumu["RIVERS"].finalize()

        self.assertEqual(cumu["RIVERS"].teams, [0, 0, 1525.75, 1320.25])
        self.assertEqual(cumu["RIVERS"].winner, 2)
        self.assertEqual(cumu["RIVERS"].score, 1525.75)

    def test_points_for_rounds_to_two_decimals(self):
        teams = [
            MockTeam(10, standing=1, points_for=1700.0),
            MockTeam(20, standing=2, points_for=1687.6200000000003),
        ]
        tidx = {t.team_id: idx for idx, t in enumerate(teams)}
        league = MockLeague(teams, MockSettings(playoff_team_count=1))
        cumu = award_init.cumu_initialize(2, False, False, False, False)

        awd_proc.rivers_process(cumu["RIVERS"], league, tidx)
        cumu["RIVERS"].finalize()

        self.assertEqual(cumu["RIVERS"].teams, [0, 1687.62])
        self.assertEqual(cumu["RIVERS"].score, 1687.62)

    def test_all_teams_in_playoffs_or_zero_playoff_teams(self):
        teams = [
            MockTeam(10, standing=1, points_for=1500.0),
            MockTeam(20, standing=2, points_for=1400.0),
        ]
        tidx = {t.team_id: idx for idx, t in enumerate(teams)}

        for playoff_count in (2, 0):
            league = MockLeague(teams, MockSettings(playoff_team_count=playoff_count))
            cumu = award_init.cumu_initialize(2, False, False, False, False)
            awd_proc.rivers_process(cumu["RIVERS"], league, tidx)
            cumu["RIVERS"].finalize()
            self.assertEqual(cumu["RIVERS"].teams, [0, 0])
            self.assertEqual(cumu["RIVERS"].score, 0)


if __name__ == "__main__":
    unittest.main()
