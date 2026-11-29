"""Fast gameplay contract tests using the disposable SQLite handler adapter.

These exercise real handler functions and routes, but not MySQL or the browser.
"""
import random
import unittest

from verify import BackendAdapter
from model import registration


class GameplayWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.backend = BackendAdapter()
        self.client = self.backend.app.test_client()
        data = registration(random.Random(1), 'regression', 0)
        self.host = self.post('/player/host', data)
        self.assertTrue(self.host.get('success'), self.host)
        data = registration(random.Random(2), 'regression', 1)
        data['joinCode'] = self.host['joinCode']
        self.player = self.post('/player/join', data)
        self.assertTrue(self.player.get('success'), self.player)

    def tearDown(self):
        self.backend.close()

    def post(self, route, data):
        return self.client.post(route, json=data).get_json()

    def test_lobby_tracks_joined_and_removed_players(self):
        code = self.host['joinCode']
        roster = self.post('/session/players', {'sessionId': code})
        self.assertTrue(roster['success'])
        self.assertEqual({str(p['id']) for p in roster['players']}, {str(self.host['playerId']), str(self.player['playerId'])})
        self.assertTrue(self.post('/player/remove', {'playerId': self.player['playerId']})['success'])
        roster = self.post('/session/players', {'sessionId': code})
        self.assertEqual([str(p['id']) for p in roster['players']], [str(self.host['playerId'])])
        status = self.post('/session/status', {'sessionId': code, 'playerId': self.player['playerId']})
        self.assertEqual(status.get('error'), 'Player not in session')

    def test_golf_scores_are_visible_in_round_and_final_results(self):
        code = self.host['joinCode']
        for index, player in enumerate((self.host, self.player)):
            payload = {'playerId': player['playerId'], 'round': 6, 'shots': 4 + index,
                       'cost': 100, 'solverOne': 1, 'architecture': 'h', 'score': 42 + index,
                       'customPerformanceWeight': 50, 'reasoning': 'A valid explanation'}
            self.assertTrue(self.post('/player/roundResult', payload).get('success'))
        current = self.post('/session/roundresults', {'sessionId': code, 'round': 6})
        scores = {str(p['id']): p['score'] for p in current['results']}
        self.assertEqual(scores[str(self.host['playerId'])], 42)
        self.assertEqual(scores[str(self.player['playerId'])], 43)
        final = self.post('/session/finalresults', {'sessionId': code})
        self.assertEqual({str(p['id']): p['scores'][0]['score'] for p in final['results']}, scores)

    def test_arm_score_is_visible_without_changing_other_players(self):
        code = self.host['joinCode']
        payload = {'playerId': self.player['playerId'], 'round': 12, 'weight': 200,
                   'cost': 100, 'solverOne': 1, 'architecture': 'h', 'score': 45}
        self.assertTrue(self.post('/player/armRoundResult', payload).get('success'))
        result = self.post('/session/armroundresults', {'sessionId': code, 'round': 12})
        players = {str(p['id']): p for p in result['results']}
        self.assertEqual(players[str(self.player['playerId'])]['score'], 45)
        self.assertNotIn('score', players[str(self.host['playerId'])])

    def test_invalid_join_and_missing_player_leave_data_unchanged(self):
        data = registration(random.Random(3), 'regression', 2)
        data['joinCode'] = 999999 if self.host['joinCode'] != 999999 else 999998
        self.assertIn('error', self.post('/player/join', data))
        payload = {'playerId': 'missing', 'round': 6, 'shots': 4, 'cost': 100,
                   'solverOne': 1, 'architecture': 'h', 'score': 42,
                   'customPerformanceWeight': 50, 'reasoning': 'A valid explanation'}
        self.assertIn('error', self.post('/player/roundResult', payload))
        self.assertEqual(self.backend.db.execute('SELECT COUNT(*) FROM RoundResult').fetchone()[0], 0)
        self.assertEqual(self.backend.db.execute('SELECT COUNT(*) FROM PlayerBrief').fetchone()[0], 2)

    def test_free_roam_keeps_separate_attempts_and_survey(self):
        player_id = self.player['playerId']
        for shots in (3, 5):
            payload = {'playerId': player_id, 'shots': shots, 'distance': 500,
                       'solver': 1, 'module': 1}
            self.assertTrue(self.post('/player/freeRoamResult', payload).get('success'))
        self.assertEqual(self.backend.db.execute('SELECT COUNT(*) FROM FreeRoamResult WHERE PlayerId = ?', (player_id,)).fetchone()[0], 2)
        survey = {'playerId': player_id, 'drive': 1, 'long': 2, 'fairway': 3,
                  'short': 4, 'putt': 5, 'entireHole': 6}
        self.assertTrue(self.post('/player/freeRoamSurvey', survey).get('success'))
        progress = self.post('/session/surveyssubmitted', {'sessionId': self.host['joinCode']})
        self.assertEqual(progress['totalPlayers'], 2)
        self.assertEqual(progress['surveysSubmitted'], 1)

    def test_advance_and_end_are_visible_to_players(self):
        code = self.host['joinCode']
        self.assertTrue(self.post('/session/advance', {'sessionId': code, 'expectedRound': 0})['success'])
        status = self.post('/session/status', {'sessionId': code, 'playerId': self.player['playerId']})
        self.assertEqual(status['session']['round'], 1)
        self.assertTrue(self.post('/session/end', {'sessionId': code})['success'])
        status = self.post('/session/status', {'sessionId': code, 'playerId': self.player['playerId']})
        self.assertIsNotNone(status['session']['endDate'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
