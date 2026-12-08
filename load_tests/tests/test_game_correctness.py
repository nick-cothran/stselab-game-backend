"""Game-handler regression cases using the existing disposable SQLite adapter.

Expected failures document current bugs. Set STSE_STRICT_REGRESSION=1 to run
them as ordinary failing tests. Remove the decorator when fixing each bug.
These tests do not replace transaction and concurrency tests against real MySQL.
"""
import os
import random
import unittest

from verify import BackendAdapter
from model import registration


known_issue = (lambda case: case) if os.environ.get('STSE_STRICT_REGRESSION') == '1' else unittest.expectedFailure


class GameCorrectnessTests(unittest.TestCase):
    def setUp(self):
        self.backend = BackendAdapter()
        self.client = self.backend.app.test_client()

    def tearDown(self):
        self.backend.close()

    def register_host(self):
        result = self.client.post('/player/host', json=registration(random.Random(1), 'test', 0)).get_json()
        self.assertTrue(result.get('success'), result)
        return result

    def golf_result(self, player_id, reasoning='A valid answer'):
        return {'playerId': str(player_id), 'round': 6, 'shots': 4, 'cost': 120,
                'solverOne': 1, 'solverTwo': None, 'solverThree': None,
                'architecture': 'h', 'score': 42, 'customPerformanceWeight': 50,
                'reasoning': reasoning}

    def arm_result(self, player_id):
        return {'playerId': str(player_id), 'round': 12, 'weight': 200, 'cost': 100,
                'solverOne': 1, 'solverTwo': None, 'solverThree': None,
                'solverFour': None, 'architecture': 'h', 'score': 42}

    def test_host_and_join_create_complete_player_records(self):
        host = self.register_host()
        data = registration(random.Random(2), 'test', 1)
        data['joinCode'] = host['joinCode']
        result = self.client.post('/player/join', json=data).get_json()
        self.assertTrue(result.get('success'), result)
        for player in (host['playerId'], result['playerId']):
            for table in ('PlayerBrief', 'PlayerInformation'):
                row = self.backend.db.execute(f'SELECT Id FROM {table} WHERE Id = ?', (str(player),)).fetchone()
                self.assertIsNotNone(row, f'{table} missing player')

    def test_host_and_join_receive_the_same_assignment_as_the_roster(self):
        host = self.register_host()
        data = registration(random.Random(2), 'test', 1)
        data['joinCode'] = host['joinCode']
        player = self.client.post('/player/join', json=data).get_json()
        self.assertTrue(player.get('success'), player)

        roster = self.client.post('/session/players', json={'sessionId': host['joinCode']}).get_json()
        self.assertTrue(roster.get('success'), roster)
        self.assertIs(host['requiresOnboarding'], True)
        self.assertIs(player['requiresOnboarding'], False)
        self.assertEqual({row['id']: row['requiresOnboarding'] for row in roster['players']}, {
            host['playerId']: True,
            player['playerId']: False,
        })

    def test_host_accepts_apostrophes_and_preserves_name(self):
        data = registration(random.Random(1), 'test', 0)
        data['name'] = "O'Brien"
        result = self.client.post('/player/host', json=data).get_json()
        self.assertTrue(result.get('success'), result)
        row = self.backend.db.execute('SELECT Name FROM PlayerBrief WHERE Id = ?', (str(result['playerId']),)).fetchone()
        self.assertEqual(row['Name'], data['name'])

    def test_failed_host_registration_does_not_leave_a_session(self):
        self.backend.db.execute("CREATE TRIGGER fail_player_information BEFORE INSERT ON PlayerInformation BEGIN SELECT RAISE(ABORT, 'injected failure'); END")
        result = self.client.post('/player/host', json=registration(random.Random(1), 'test', 0)).get_json()
        self.assertFalse(result.get('success'), result)
        self.assertEqual(self.backend.db.execute('SELECT COUNT(*) FROM Session').fetchone()[0], 0)
        self.assertEqual(self.backend.db.execute('SELECT COUNT(*) FROM PlayerBrief').fetchone()[0], 0)

    def test_join_accepts_quotes_and_preserves_registration_answers(self):
        host = self.register_host()
        data = registration(random.Random(2), 'test', 1)
        data.update(joinCode=host['joinCode'], participationReason="I'm here; -- learning")
        result = self.client.post('/player/join', json=data).get_json()
        self.assertTrue(result.get('success'), result)
        row = self.backend.db.execute('SELECT ParticipationReason FROM PlayerInformation WHERE Id = ?', (str(result['playerId']),)).fetchone()
        self.assertEqual(row['ParticipationReason'], data['participationReason'])

    def test_failed_join_does_not_leave_a_lobby_player(self):
        host = self.register_host()
        self.backend.db.execute("CREATE TRIGGER fail_player_information BEFORE INSERT ON PlayerInformation BEGIN SELECT RAISE(ABORT, 'injected failure'); END")
        data = registration(random.Random(2), 'test', 1)
        data['joinCode'] = host['joinCode']
        result = self.client.post('/player/join', json=data).get_json()
        self.assertFalse(result.get('success'), result)
        count = self.backend.db.execute('SELECT COUNT(*) FROM PlayerBrief WHERE SessionId = ?', (host['joinCode'],)).fetchone()[0]
        self.assertEqual(count, 1)

    def test_golf_reasoning_preserves_apostrophes(self):
        host = self.register_host()
        data = self.golf_result(host['playerId'], "The player's choice is better")
        result = self.client.post('/player/roundResult', json=data).get_json()
        self.assertTrue(result.get('success'), result)
        row = self.backend.db.execute('SELECT Reasoning FROM RoundResult WHERE PlayerId = ?', (str(host['playerId']),)).fetchone()
        self.assertEqual(row['Reasoning'], data['reasoning'])

    def test_dice_reasoning_preserves_apostrophes(self):
        host = self.register_host()
        data = {'playerId': str(host['playerId']), 'onboarding': True, 'd6': 2,
                'score': 25, 'reasoning': "It's my preferred choice"}
        result = self.client.post('/player/diceResult', json=data).get_json()
        self.assertTrue(result.get('success'), result)
        row = self.backend.db.execute('SELECT Reasoning FROM DiceResult WHERE PlayerId = ?', (str(host['playerId']),)).fetchone()
        self.assertEqual(row['Reasoning'], data['reasoning'])

    def test_different_golf_rounds_remain_distinct(self):
        host = self.register_host()
        data = self.golf_result(host['playerId'])
        for round_number in (6, 7):
            data['round'] = round_number
            self.assertTrue(self.client.post('/player/roundResult', json=data).get_json().get('success'))
        count = self.backend.db.execute('SELECT COUNT(*) FROM RoundResult WHERE PlayerId = ?', (str(host['playerId']),)).fetchone()[0]
        self.assertEqual(count, 2)

    def test_retrying_golf_save_does_not_duplicate_result(self):
        host = self.register_host()
        payload = self.golf_result(host['playerId'])
        for _ in range(2):
            self.assertTrue(self.client.post('/player/roundResult', json=payload).get_json().get('success'))
        count = self.backend.db.execute('SELECT COUNT(*) FROM RoundResult WHERE PlayerId = ? AND Round = 6', (str(host['playerId']),)).fetchone()[0]
        self.assertEqual(count, 1)

    def test_retrying_arm_save_does_not_duplicate_result(self):
        host = self.register_host()
        payload = self.arm_result(host['playerId'])
        for _ in range(2):
            self.assertTrue(self.client.post('/player/armRoundResult', json=payload).get_json().get('success'))
        count = self.backend.db.execute('SELECT COUNT(*) FROM ArmRoundResult WHERE PlayerId = ? AND Round = 12', (str(host['playerId']),)).fetchone()[0]
        self.assertEqual(count, 1)

    def test_duplicate_advance_does_not_skip_a_round(self):
        host = self.register_host()
        payload = {'sessionId': host['joinCode'], 'expectedRound': 0}
        self.assertTrue(self.client.post('/session/advance', json=payload).get_json().get('success'))
        self.client.post('/session/advance', json=payload)
        row = self.backend.db.execute('SELECT Round FROM Session WHERE JoinCode = ?', (host['joinCode'],)).fetchone()
        self.assertEqual(row['Round'], 1)
        self.assertTrue(self.client.post('/session/advance', json=payload).get_json().get('success'))
        next_payload = {'sessionId': host['joinCode'], 'expectedRound': 1}
        self.assertTrue(self.client.post('/session/advance', json=next_payload).get_json().get('success'))
        stale = self.client.post('/session/advance', json=payload).get_json()
        self.assertEqual(stale.get('round'), 2)
        self.assertIn('error', stale)

    def test_advance_rejects_invalid_round_and_unknown_session(self):
        host = self.register_host()
        for value in (None, -1, True, '0', 0.5):
            response = self.client.post('/session/advance', json={'sessionId': host['joinCode'], 'expectedRound': value}).get_json()
            self.assertIn('error', response)
        response = self.client.post('/session/advance', json={'sessionId': 'missing', 'expectedRound': 0}).get_json()
        self.assertIn('error', response)
        row = self.backend.db.execute('SELECT Round FROM Session WHERE JoinCode = ?', (host['joinCode'],)).fetchone()
        self.assertEqual(row['Round'], 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
