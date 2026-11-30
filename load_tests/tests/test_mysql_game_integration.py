"""Opt-in tests against a freshly created local MySQL database.

Set STSE_TEST_MYSQL=1, STSE_TEST_MYSQL_USER and STSE_TEST_MYSQL_PASSWORD.
The account must be allowed to create and drop a database. Connections are
restricted to 127.0.0.1. Never point these tests at a shared or hosted database.
Some assertions describe known unfixed bugs and therefore currently fail.
"""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import random
import re
import sys
import threading
import unittest
from unittest.mock import patch
import uuid

import pymysql
from flask import Flask

BACKEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(BACKEND / 'load_tests'))
from model import registration


@unittest.skipUnless(os.environ.get('STSE_TEST_MYSQL') == '1', 'Set STSE_TEST_MYSQL=1 for disposable local MySQL integration tests')
class MySQLGameIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import users
        import session
        if 'STSE_TEST_MYSQL_USER' not in os.environ or 'STSE_TEST_MYSQL_PASSWORD' not in os.environ:
            raise RuntimeError('Set STSE_TEST_MYSQL_USER and STSE_TEST_MYSQL_PASSWORD for the local test server')
        cls.settings = {
            'host': '127.0.0.1',
            'port': int(os.environ.get('STSE_TEST_MYSQL_PORT', '3306')),
            'user': os.environ['STSE_TEST_MYSQL_USER'],
            'password': os.environ['STSE_TEST_MYSQL_PASSWORD'],
            'charset': 'utf8mb4',
            'connect_timeout': 5,
            'init_command': "SET SESSION sql_mode = 'STRICT_ALL_TABLES'",
        }
        cls.database = 'stse_test_' + uuid.uuid4().hex
        cls.admin = pymysql.connect(**cls.settings, autocommit=True)
        with cls.admin.cursor() as cursor:
            cursor.execute(f'CREATE DATABASE `{cls.database}` CHARACTER SET utf8mb4')
        cls.addClassCleanup(cls.admin.close)
        cls.addClassCleanup(cls._drop_database)
        with cls.connect() as connection:
            with connection.cursor() as cursor:
                for filename in ('databaseStructure.sql', 'armDatabaseStructure.sql'):
                    sql = (BACKEND / filename).read_text(encoding='utf-8')
                    sql = sql.split('-- Queries for saving csv files')[0]
                    sql = re.sub(r'--[^\n]*', '', sql)
                    for statement in sql.split(';'):
                        if statement.strip():
                            cursor.execute(statement)
            connection.commit()
        cls.app = Flask(__name__)
        for route, handler in (
            ('/player/host', users.host), ('/player/join', users.join),
            ('/player/roundResult', users.roundResult), ('/player/armRoundResult', users.armRoundResult),
            ('/player/diceResult', users.diceResult),
            ('/session/advance', session.advanceSession),
        ):
            cls.app.add_url_rule(route, route, handler, methods=['POST'])
        cls.users_patch = patch.object(users, 'get_game_connection', cls.connect)
        cls.session_patch = patch.object(session, 'get_game_connection', cls.connect)
        cls.users_patch.start()
        cls.session_patch.start()
        cls.addClassCleanup(cls.users_patch.stop)
        cls.addClassCleanup(cls.session_patch.stop)

    @classmethod
    def _drop_database(cls):
        with cls.admin.cursor() as cursor:
            cursor.execute(f'DROP DATABASE `{cls.database}`')

    @classmethod
    def connect(cls):
        return pymysql.connect(**cls.settings, database=cls.database)

    def setUp(self):
        self.client = self.app.test_client()

    def host(self):
        data = registration(random.Random(), 'mysql', random.randrange(1000000))
        response = self.client.post('/player/host', json=data).get_json()
        self.assertTrue(response.get('success'), response)
        return response

    def rows(self, query, params=()):
        with self.connect() as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, params)
                return cursor.fetchall()

    def test_host_and_join_are_written_to_mysql(self):
        host = self.host()
        data = registration(random.Random(2), 'mysql', 1)
        data['joinCode'] = host['joinCode']
        result = self.client.post('/player/join', json=data).get_json()
        self.assertTrue(result.get('success'), result)
        self.assertEqual(len(self.rows('SELECT Id FROM PlayerInformation WHERE Id = %s', (str(result['playerId']),))), 1)

    def test_host_accepts_and_preserves_quotes_and_unicode(self):
        data = registration(random.Random(1), 'mysql', 0)
        data['name'] = "Zoë O'Brien"
        result = self.client.post('/player/host', json=data).get_json()
        self.assertTrue(result.get('success'), result)
        self.assertEqual(self.rows('SELECT Name FROM PlayerBrief WHERE Id = %s', (str(result['playerId']),))[0][0], data['name'])

    def test_registration_failure_rolls_back_all_rows(self):
        host = self.host()
        data = registration(random.Random(2), 'mysql', 1)
        data.update(joinCode=host['joinCode'], university='X' * 300)
        before = self.rows('SELECT COUNT(*) FROM PlayerBrief WHERE SessionId = %s', (host['joinCode'],))[0][0]
        result = self.client.post('/player/join', json=data).get_json()
        self.assertFalse(result.get('success'), result)
        after = self.rows('SELECT COUNT(*) FROM PlayerBrief WHERE SessionId = %s', (host['joinCode'],))[0][0]
        self.assertEqual(after, before)

    def test_failed_host_leaves_no_session_or_player(self):
        before_sessions = self.rows('SELECT COUNT(*) FROM Session')[0][0]
        before_players = self.rows('SELECT COUNT(*) FROM PlayerBrief')[0][0]
        data = registration(random.Random(7), 'mysql', 0)
        data['university'] = 'X' * 300
        result = self.client.post('/player/host', json=data).get_json()
        self.assertFalse(result.get('success'), result)
        self.assertEqual(self.rows('SELECT COUNT(*) FROM Session')[0][0], before_sessions)
        self.assertEqual(self.rows('SELECT COUNT(*) FROM PlayerBrief')[0][0], before_players)

    def test_special_characters_and_sql_payload_are_saved_as_text(self):
        data = registration(random.Random(4), 'mysql', 0)
        data['name'] = "Zoë O'Brien; --" + chr(92)
        data['participationReason'] = "'); DROP TABLE PlayerBrief; --"
        result = self.client.post('/player/host', json=data).get_json()
        self.assertTrue(result.get('success'), result)
        rows = self.rows('SELECT Name, ParticipationReason FROM PlayerInformation WHERE Id = %s', (str(result['playerId']),))
        self.assertEqual(rows[0], (data['name'], data['participationReason']))
        self.assertGreaterEqual(self.rows('SELECT COUNT(*) FROM PlayerBrief')[0][0], 1)

    def test_game_submissions_preserve_special_text_and_null_solvers(self):
        host = self.host()
        answer = "Player's choice; -- \\ path"
        payload = {'playerId': str(host['playerId']), 'round': 6, 'shots': 4, 'cost': 100,
                   'solverOne': 1, 'solverTwo': None, 'solverThree': None, 'architecture': 'h',
                   'score': 42, 'customPerformanceWeight': 50, 'reasoning': answer}
        result = self.client.post('/player/roundResult', json=payload).get_json()
        self.assertTrue(result.get('success'), result)
        row = self.rows('SELECT Reasoning, SolverOne, SolverTwo, SolverThree FROM RoundResult WHERE PlayerId = %s', (str(host['playerId']),))[0]
        self.assertEqual(row, (answer, 1, None, None))

    def test_player_id_injection_cannot_write_another_players_result(self):
        host = self.host()
        payload = {'playerId': "' OR '1'='1", 'round': 6, 'shots': 4, 'cost': 100,
                   'solverOne': 1, 'architecture': 'h', 'score': 42,
                   'customPerformanceWeight': 50, 'reasoning': 'test'}
        result = self.client.post('/player/roundResult', json=payload).get_json()
        self.assertFalse(result.get('success'), result)
        self.assertEqual(self.rows('SELECT COUNT(*) FROM RoundResult WHERE PlayerId = %s', (str(host['playerId']),))[0][0], 0)

    def test_conflicting_retry_preserves_original_result(self):
        host = self.host()
        payload = {'playerId': str(host['playerId']), 'round': 6, 'shots': 4, 'cost': 100,
                   'solverOne': 1, 'architecture': 'h', 'score': 42,
                   'customPerformanceWeight': 50, 'reasoning': 'answer'}
        self.assertTrue(self.client.post('/player/roundResult', json=payload).get_json()['success'])
        payload['shots'] = 9
        self.assertTrue(self.client.post('/player/roundResult', json=payload).get_json()['conflict'])
        self.assertEqual(self.rows('SELECT Shots FROM RoundResult WHERE PlayerId = %s', (str(host['playerId']),)), ((4,),))

    def test_dice_final_retry_updates_one_owned_record(self):
        host = self.host()
        initial = {'playerId': str(host['playerId']), 'onboarding': False, 'score': 25, 'd6': 1}
        first = self.client.post('/player/diceResult', json=initial).get_json()
        self.assertTrue(first.get('success'), first)
        final = {'playerId': str(host['playerId']), 'diceResultId': first['diceResultId'],
                 'finalReasoning': "It's my answer", 'reasoning2': 'second'}
        for _ in range(2):
            self.assertTrue(self.client.post('/player/diceResult', json=final).get_json().get('success'))
        self.assertEqual(self.rows('SELECT COUNT(*), MAX(FinalReasoning) FROM DiceResult WHERE PlayerId = %s', (str(host['playerId']),))[0], (1, final['finalReasoning']))
        final['playerId'] = 'different-player'
        self.assertFalse(self.client.post('/player/diceResult', json=final).get_json().get('success'))

    def test_concurrent_golf_retries_create_one_result(self):
        host = self.host()
        payload = {'playerId': str(host['playerId']), 'round': 6, 'shots': 4, 'cost': 100,
                   'solverOne': 1, 'architecture': 'h', 'score': 42,
                   'customPerformanceWeight': 50, 'reasoning': 'Test answer'}
        barrier = threading.Barrier(2, timeout=5)
        def submit(_):
            with self.app.test_client() as client:
                barrier.wait()
                return client.post('/player/roundResult', json=payload).get_json()
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(submit, range(2)))
        self.assertTrue(all(result.get('success') for result in results), results)
        self.assertEqual(self.rows('SELECT COUNT(*) FROM RoundResult WHERE PlayerId = %s AND Round = %s', (str(host['playerId']), 6))[0][0], 1)

    def test_concurrent_arm_retries_create_one_result(self):
        host = self.host()
        payload = {'playerId': str(host['playerId']), 'round': 12, 'weight': 200, 'cost': 100,
                   'solverOne': 1, 'architecture': 'h', 'score': 42}
        barrier = threading.Barrier(2, timeout=5)
        def submit(_):
            with self.app.test_client() as client:
                barrier.wait()
                return client.post('/player/armRoundResult', json=payload).get_json()
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(submit, range(2)))
        self.assertTrue(all(result.get('success') for result in results), results)
        self.assertEqual(self.rows('SELECT COUNT(*) FROM ArmRoundResult WHERE PlayerId = %s AND Round = %s', (str(host['playerId']), 12))[0][0], 1)

    def test_many_different_players_can_save_concurrently(self):
        host = self.host()
        players = [str(uuid.uuid4()) for _ in range(30)]
        with self.connect() as connection, connection.cursor() as cursor:
            cursor.executemany('INSERT INTO PlayerBrief (Id, Name, Color, SessionId) VALUES (%s, %s, %s, %s)',
                               [(player, 'Test', 'blue', host['joinCode']) for player in players])
            connection.commit()

        for endpoint, table, data in (
            ('/player/roundResult', 'RoundResult', {'round': 6, 'shots': 4, 'cost': 100, 'solverOne': 1,
                                                   'architecture': 'h', 'score': 42,
                                                   'customPerformanceWeight': 50, 'reasoning': 'test'}),
            ('/player/armRoundResult', 'ArmRoundResult', {'round': 12, 'weight': 200, 'cost': 100,
                                                         'solverOne': 1, 'architecture': 'h', 'score': 42}),
        ):
            with self.subTest(endpoint=endpoint):
                barrier = threading.Barrier(len(players), timeout=15)
                def submit(player):
                    with self.app.test_client() as client:
                        barrier.wait()
                        return client.post(endpoint, json={**data, 'playerId': player}).get_json()
                with ThreadPoolExecutor(max_workers=len(players)) as executor:
                    responses = list(executor.map(submit, players))
                self.assertTrue(all(response.get('success') for response in responses), responses)
                placeholders = ', '.join(['%s'] * len(players))
                counts = self.rows(f'SELECT PlayerId, COUNT(*) FROM {table} WHERE PlayerId IN ({placeholders}) GROUP BY PlayerId', tuple(players))
                self.assertEqual(len(counts), len(players))
                self.assertTrue(all(count == 1 for _, count in counts), counts)

    def test_concurrent_conflicting_retries_keep_the_first_saved_golf_result(self):
        host = self.host()
        payload = {'playerId': str(host['playerId']), 'round': 6, 'shots': 4, 'cost': 100,
                   'solverOne': 1, 'architecture': 'h', 'score': 42,
                   'customPerformanceWeight': 50, 'reasoning': 'answer'}
        barrier = threading.Barrier(2, timeout=10)
        def submit(shots):
            with self.app.test_client() as client:
                barrier.wait()
                return client.post('/player/roundResult', json={**payload, 'shots': shots}).get_json()
        with ThreadPoolExecutor(max_workers=2) as executor:
            responses = list(executor.map(submit, (4, 9)))
        self.assertEqual(sum(bool(response.get('success')) for response in responses), 1, responses)
        self.assertEqual(sum(bool(response.get('conflict')) for response in responses), 1, responses)
        self.assertEqual(len(self.rows('SELECT Shots FROM RoundResult WHERE PlayerId = %s AND Round = %s',
                                       (str(host['playerId']), 6))), 1)

    def test_same_player_retries_use_fresh_snapshots_from_pool(self):
        from sqlalchemy import create_engine
        import users
        host = self.host()
        payload = {'playerId': str(host['playerId']), 'round': 6, 'shots': 4, 'cost': 100,
                   'solverOne': 1, 'architecture': 'h', 'score': 42,
                   'customPerformanceWeight': 50, 'reasoning': 'answer'}
        engine = create_engine('mysql+pymysql://', creator=self.connect, pool_size=2,
                               max_overflow=0, pool_reset_on_return='rollback')
        self.addCleanup(engine.dispose)
        # An old connection previously used for a consistent read must not
        # carry that snapshot into the next borrow from the pool.
        conn = engine.raw_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute('SELECT COUNT(*) FROM RoundResult')
                cursor.fetchone()
        finally:
            conn.close()
        barrier = threading.Barrier(2, timeout=10)
        def submit(_):
            with self.app.test_client() as client:
                barrier.wait()
                return client.post('/player/roundResult', json=payload).get_json()
        with patch.object(users, 'get_game_connection', engine.raw_connection):
            with ThreadPoolExecutor(max_workers=2) as executor:
                responses = list(executor.map(submit, range(2)))
        self.assertTrue(all(response.get('success') for response in responses), responses)
        self.assertEqual(self.rows('SELECT COUNT(*) FROM RoundResult WHERE PlayerId = %s AND Round = %s',
                                   (str(host['playerId']), 6))[0][0], 1)

    def test_retry_after_lost_response_does_not_duplicate_golf_result(self):
        host = self.host()
        payload = {'playerId': str(host['playerId']), 'round': 6, 'shots': 4, 'cost': 100,
                   'solverOne': 1, 'architecture': 'h', 'score': 42,
                   'customPerformanceWeight': 50, 'reasoning': 'Test answer'}
        # Discard the first successful response to model a client losing it after commit.
        first = self.client.post('/player/roundResult', json=payload).get_json()
        self.assertTrue(first.get('success'), first)
        retry = self.client.post('/player/roundResult', json=payload).get_json()
        self.assertTrue(retry.get('success'), retry)
        self.assertEqual(self.rows('SELECT COUNT(*) FROM RoundResult WHERE PlayerId = %s AND Round = %s', (str(host['playerId']), 6))[0][0], 1)

    def test_concurrent_advance_does_not_skip_round(self):
        host = self.host()
        payload = {'sessionId': host['joinCode'], 'expectedRound': 0}
        barrier = threading.Barrier(2, timeout=5)
        def advance(_):
            with self.app.test_client() as client:
                barrier.wait()
                return client.post('/session/advance', json=payload).get_json()
        with ThreadPoolExecutor(max_workers=2) as executor:
            responses = list(executor.map(advance, range(2)))
        self.assertTrue(all(response.get('success') for response in responses), responses)
        self.assertTrue(self.client.post('/session/advance', json=payload).get_json().get('success'))
        self.assertEqual(self.rows('SELECT Round FROM Session WHERE JoinCode = %s', (host['joinCode'],))[0][0], 1)
