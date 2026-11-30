"""Disposable local MySQL coverage for Design Process SQL and legacy login."""
import hashlib
import os
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch
import uuid

import pymysql
from flask import Flask

BACKEND = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BACKEND))


@unittest.skipUnless(os.environ.get('STSE_TEST_MYSQL') == '1', 'Requires disposable local MySQL')
class MySQLDesignProcessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import designProcess as design
        cls.design = design
        cls.settings = dict(host='127.0.0.1', port=int(os.environ.get('STSE_TEST_MYSQL_PORT', '3306')),
                            user=os.environ['STSE_TEST_MYSQL_USER'], password=os.environ['STSE_TEST_MYSQL_PASSWORD'],
                            charset='utf8mb4', connect_timeout=5,
                            init_command="SET SESSION sql_mode = 'STRICT_ALL_TABLES'")
        cls.database = 'stse_test_' + uuid.uuid4().hex
        cls.admin = pymysql.connect(**cls.settings, autocommit=True)
        cls.addClassCleanup(cls.admin.close)
        with cls.admin.cursor() as cursor:
            cursor.execute(f'CREATE DATABASE `{cls.database}` CHARACTER SET utf8mb4')
        cls.addClassCleanup(cls.drop_database)
        with cls.connect() as connection:
            with connection.cursor() as cursor:
                sql = re.sub(r'--[^\n]*', '', (BACKEND / 'designProcess.sql').read_text(encoding='utf-8'))
                for statement in sql.split(';'):
                    if statement.strip():
                        cursor.execute(statement)
            connection.commit()
        patcher = patch.multiple(design, VT_MYSQL_HOST='127.0.0.1', VT_MYSQL_PORT=str(cls.settings['port']),
                                 VT_MYSQL_USER=cls.settings['user'], VT_MYSQL_PASSWORD=cls.settings['password'],
                                 VT_MYSQL_DESIGN_PROCESS_DB=cls.database)
        patcher.start()
        cls.addClassCleanup(patcher.stop)
        cls.app = Flask(__name__)
        for name in ('saveNewUser', 'checkEmailExists', 'saveNewMeasurementPeriod', 'checkDuplicateMeasurementPeriod',
                     'exitSurvey', 'leaveProject', 'checkLogin', 'getUserDetails', 'getActivityRecordsForPeriod'):
            cls.app.add_url_rule('/' + name, name, getattr(design, name), methods=['POST'])

    @classmethod
    def connect(cls):
        return pymysql.connect(**cls.settings, database=cls.database)

    @classmethod
    def drop_database(cls):
        with cls.admin.cursor() as cursor:
            cursor.execute(f'DROP DATABASE `{cls.database}`')

    def post(self, endpoint, data):
        return self.app.test_client().post('/' + endpoint, json=data).get_json()

    def rows(self, query, params=()):
        with self.connect() as connection, connection.cursor() as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()

    def test_special_characters_registration_measurement_and_exit(self):
        suffix = uuid.uuid4().hex[:8]
        email = "o'brien-" + suffix + "@example.com"
        answer = "O'Brien; -- \\ test"
        numeric = ('age', 'aerodynamicsSpecialization', 'computerScienceSpecialization',
                   'electricalEngineeringSpecialization', 'electromagneticsSpecialization',
                   'environmentalTestingSpecialization', 'logisticsSpecialization',
                   'manufacturingSpecialization', 'mechanicalDesignSpecialization',
                   'operationsResearchSpecialization', 'projectManagementSpecialization',
                   'systemsEngineeringSpecialization', 'structuralAnalysisSpecialization',
                   'threatAnalysisSpecialization', 'otherSpecialization', 'shipyardAgency',
                   'navseaAgency', 'nswcDahlgrenAgency', 'nswcCarderockAgency', 'opnavAgency',
                   'pentagonAgency', 'otherAgency', 'riskAnalysisExperience', 'supplierExperience',
                   'projectContextFamiliarity', 'navyPlatformFamiliarity', 'designChangeCharacteristicsFamiliarity')
        data = {key: 0 for key in numeric}
        data.update(email=email, employer=answer, joinedProjectDate='2026-01-01')
        result = self.post('saveNewUser', data)
        self.assertTrue(result.get('success'), result)
        self.assertEqual(self.rows('SELECT Employer FROM User WHERE Email = %s', (email,))[0][0], answer)
        self.assertTrue(self.post('checkEmailExists', {'email': email}).get('success'))
        self.assertFalse(self.post('checkEmailExists', {'email': "' OR 1=1 -- "}).get('success'))
        period = dict(email=email, startDate='2026-01-01', endDate='2026-01-02', entered='2026-01-03',
                      totalDuration=2, duplicateDateDecision=0,
                      activities=[dict(type='review', duration=2, question1=answer)])
        result = self.post('saveNewMeasurementPeriod', period)
        self.assertTrue(result.get('success'), result)
        self.assertEqual(self.rows('SELECT Question1 FROM ActivityRecord')[0][0], answer)
        self.assertTrue(self.post('checkDuplicateMeasurementPeriod', period).get('isDuplicate'))
        period['duplicateDateDecision'] = 1
        result = self.post('saveNewMeasurementPeriod', period)
        self.assertTrue(result.get('success'), result)
        self.assertEqual(self.rows('SELECT COUNT(*) FROM ActivityRecord')[0][0], 2)
        period['duplicateDateDecision'] = 2
        result = self.post('saveNewMeasurementPeriod', period)
        self.assertTrue(result.get('success'), result)
        self.assertEqual(self.rows('SELECT COUNT(*) FROM ActivityRecord')[0][0], 1)
        self.assertEqual(self.rows('SELECT Question1 FROM ActivityRecord')[0][0], answer)
        self.assertTrue(self.post('exitSurvey', {'name': answer, 'email': email}).get('success'))
        self.assertEqual(self.rows('SELECT Username FROM ExitSurvey WHERE Email = %s', (email,))[0][0], answer)
        self.assertTrue(self.post('leaveProject', {'email': email, 'leaveProjectDate': '2026-03-01'}).get('success'))
        self.assertEqual(self.rows('SELECT LeftProjectDate FROM User WHERE Email = %s', (email,))[0][0], '2026-03-01')

    def test_existing_admin_password_hash_still_works(self):
        password = "old'pass;--"
        # Expected hash uses the previous sanitization rules, independently of
        # the implementation being tested.
        legacy_password = password.replace("'", "''").replace(';', '').replace('--', '- -')
        hashed = hashlib.sha512((self.design.VT_MYSQL_PASSWORD_SALT + legacy_password).encode()).hexdigest()
        with self.connect() as connection, connection.cursor() as cursor:
            cursor.execute('INSERT INTO User (Email, Password) VALUES (%s, %s) ON DUPLICATE KEY UPDATE Password = %s', ('admin', hashed, hashed))
            connection.commit()
        result = self.post('checkLogin', {'email': 'admin', 'password': password})
        self.assertTrue(result.get('success'), result)
        self.assertEqual(result['token'], hashed)
        self.assertFalse(self.post('checkLogin', {'email': 'admin', 'password': "' OR 1=1 --"}).get('success'))
        self.assertTrue(self.post('getUserDetails', {'adminEmail': 'admin', 'token': hashed, 'email': 'admin'}).get('success'))

    def test_missing_password_differs_from_explicit_null_as_before(self):
        hashed = hashlib.sha512((self.design.VT_MYSQL_PASSWORD_SALT + 'None').encode()).hexdigest()
        with self.connect() as connection, connection.cursor() as cursor:
            cursor.execute('INSERT INTO User (Email, Password) VALUES (%s, %s) ON DUPLICATE KEY UPDATE Password = %s', ('admin', hashed, hashed))
            connection.commit()
        self.assertFalse(self.post('checkLogin', {'email': 'admin'}).get('success'))
        self.assertTrue(self.post('checkLogin', {'email': 'admin', 'password': None}).get('success'))
