# Contains endpoints for user actions

import json
import random
import uuid
from dotenv import load_dotenv
load_dotenv()
from datetime import datetime
from flask import (request, jsonify)
import pymysql
import pymysql.cursors
from database import get_game_connection
from onboarding import requires_onboarding

# Registration writes both player records using the same connection and transaction.
def _insertPlayer(cursor, playerId, joinCode, data):
    playerId = str(playerId)
    cursor.execute(
        "INSERT INTO PlayerBrief (Id, Name, Color, SessionId) VALUES (%s, %s, %s, %s)",
        (playerId, str(data.get('name')), str(data.get('color')), str(joinCode)),
    )
    # Keep the existing text representation for optional answers for compatibility
    # with records already stored by the application.
    fields = (
        'name', 'participationReason', 'gender', 'age', 'residence', 'ethnicity',
        'isCollegeStudent', 'university', 'degreeProgram', 'yearsInProgram',
        'highSchoolEducation', 'bachelorsEducation', 'mastersEducation',
        'doctorateEducation', 'otherEducation', 'otherEducationName',
        'riskAnalysisExperience', 'supplierExperience',
        'proposalOrStatementOfWorkExperience', 'bidsForRequestsExperience',
        'systemArchitectureExperience', 'golfExperience',
        'systemsEngineeringExpertise', 'statementOfWorkExpertise',
    )
    answers = tuple(
        int(bool(data.get(field))) if field == 'isCollegeStudent' else str(data.get(field))
        for field in fields
    )
    cursor.execute(
        "INSERT INTO PlayerInformation "
        "(Id, Name, ParticipationReason, Gender, Age, Residence, Ethnicity, "
        "IsCollegeStudent, University, DegreeProgram, YearsInProgram, "
        "HighSchoolEducation, BachelorsEducation, MastersEducation, DoctorateEducation, "
        "OtherEducation, OtherEducationName, RiskAnalysisExperience, SupplierExperience, "
        "ProposalOrStatementOfWorkExperience, BidsForRequestsExperience, "
        "SystemArchitectureExperience, GolfExperience, SystemsEngineeringExpertise, "
        "StatementOfWorkExpertise) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, "
        "%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
        (playerId,) + answers,
    )


# Create the session and both player records together, or leave none behind.
def host():
    db = None
    cursor = None
    try:
        data = request.json
        if data.get('name') is None or data.get('color') is None:
            return jsonify({"error": "Missing required parameters"})
        db = get_game_connection()
        cursor = db.cursor(pymysql.cursors.DictCursor)
        joinCode = random.randint(100000, 999999)
        while True:
            cursor.execute("SELECT * FROM Session WHERE JoinCode = %s", (str(joinCode),))
            if cursor.fetchone() is None:
                break
            joinCode = random.randint(100000, 999999)
        cursor.execute(
            "INSERT INTO Session (JoinCode, Round, StartDate, EndDate) "
            "VALUES (%s, 0, CURRENT_TIMESTAMP(), NULL)", (str(joinCode),)
        )
        playerId = uuid.uuid4()
        _insertPlayer(cursor, playerId, joinCode, data)
        db.commit()
        return jsonify({"success": True, "joinCode": joinCode, "playerId": playerId,
                        "requiresOnboarding": requires_onboarding(playerId)})
    except Exception as e:
        if db is not None:
            db.rollback()
        print(e)
        return jsonify({"error": str(e)})
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            if db is not None:
                db.close()


# Joining an existing session is also a single transaction.
def join():
    db = None
    cursor = None
    try:
        data = request.json
        joinCode = data.get('joinCode')
        if data.get('name') is None or data.get('color') is None or joinCode is None:
            return jsonify({"error": "Missing required parameters"})
        db = get_game_connection()
        cursor = db.cursor(pymysql.cursors.DictCursor)
        cursor.execute("SELECT * FROM Session WHERE JoinCode = %s", (str(joinCode),))
        if cursor.fetchone() is None:
            return jsonify({"error": "Session not found"})
        playerId = uuid.uuid4()
        _insertPlayer(cursor, playerId, joinCode, data)
        db.commit()
        return jsonify({"success": True, "playerId": playerId,
                        "requiresOnboarding": requires_onboarding(playerId)})
    except Exception as e:
        if db is not None:
            db.rollback()
        print(e)
        return jsonify({"error": str(e)})
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            if db is not None:
                db.close()


# Removes a player from a session, called by the host to remove them or the player themselves to leave
# Will start with just changing session id so data remains in db for aggregate results (as they only appear after reaching tournament stages)
# but can be changed to remove player data from the database (and all reliant round results in recursive delete) if desired.
def remove():
    try:
        db = None
        cursor = None
        db = get_game_connection()

        # First check that required data is in request, must have valid playerId
        data = request.json
        playerId = data.get('playerId')

        # Create cursor to perform SQL operations on VTMySQL DB
        cursor = db.cursor(pymysql.cursors.DictCursor)

        # Ensure player exists
        sqlString = 'SELECT * FROM PlayerBrief WHERE Id = %s'
        sqlParams = (str(playerId),)
        cursor.execute(sqlString, sqlParams)
        player = cursor.fetchone()
        if player is None:
            return jsonify({"error": "Player not found"})

        sqlString = 'UPDATE PlayerBrief SET SessionId = NULL WHERE Id = %s'
        sqlParams = (str(playerId),)
        cursor.execute(sqlString, sqlParams)
        db.commit()

        return jsonify({"success": True})
    except Exception as e:
        print(e)
        return jsonify({"error": str(e)})
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            if db is not None:
                db.close()


def _saveRoundOnce(cursor, player_id, round_number, table, columns, values):
    """Serialize result writes per player; retain the first saved result."""
    cursor.execute('SELECT Id FROM PlayerBrief WHERE Id = %s FOR UPDATE', (str(player_id),))
    if cursor.fetchone() is None:
        return {'error': 'Player not found'}
    # This must be the transaction's first consistent read, after acquiring the
    # player lock: under REPEATABLE READ it sees the preceding writer's commit.
    # A locking read here takes gap locks and deadlocks unrelated players.
    # Table and column names are fixed by the callers, never request data.
    cursor.execute(f"SELECT {', '.join(columns)} FROM {table} WHERE PlayerId = %s AND Round = %s ORDER BY Id LIMIT 1",
                   (str(player_id), str(round_number)))
    existing = cursor.fetchone()
    if existing is not None:
        if all((existing[column] is None and value is None) or
               (existing[column] is not None and value is not None and str(existing[column]) == str(value))
               for column, value in zip(columns, values)):
            return {'success': True}
        return {'error': 'A different result has already been saved for this round', 'conflict': True}
    placeholders = ', '.join(['%s'] * (len(columns) + 2))
    cursor.execute(f"INSERT INTO {table} (PlayerId, Round, {', '.join(columns)}) VALUES ({placeholders})",
                   (str(player_id), str(round_number), *values))
    return {'success': True}


# Saves the result for one player for one round of the tournament. Includes shots, cost, and solvers played with
def roundResult():
    try:
        db = None
        cursor = None
        db = get_game_connection()

        # Save player's results for a round in the tournament
        # First check that required data is in request, must have valid Id for Player,
        # as well as shot, cost, and round information
        data = request.json
        id = data.get('playerId')
        shots = data.get('shots')
        cost = data.get('cost')
        solverOne = data.get('solverOne')
        solverTwo = data.get('solverTwo')
        solverThree = data.get('solverThree')
        architecture = data.get('architecture')
        round = data.get('round')
        score = data.get('score')
        customPerformanceWeight = data.get('customPerformanceWeight')
        reasoning = data.get('reasoning')

        # if score is none save it as -1
        if score is None:
            score = -1

        # Create cursor to perform SQL operations on VTMySQL DB
        cursor = db.cursor(pymysql.cursors.DictCursor)

        # Check that player exists
        response = _saveRoundOnce(cursor, id, round, 'RoundResult',
            ('Shots', 'Cost', 'SolverOne', 'SolverTwo', 'SolverThree', 'Architecture', 'Score', 'CustomPerformanceWeight', 'Reasoning'),
            (str(shots), str(cost), solverOne, solverTwo, solverThree, str(architecture), str(score), str(customPerformanceWeight), str(reasoning)))
        db.commit()
        return jsonify(response)
    except Exception as e:
        print(e)
        return jsonify({"error": str(e)})
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            if db is not None:
                db.close()

# Saves the result for one player for one round of the Mechanical Arm Mission. Includes Grams(weight), cost, architecture, score, and solvers played with
def armRoundResult():
    try:
        db = None
        cursor = None
        db = get_game_connection()

        # Save player's results for a round in the Mechanical Arm Mission
        # First check that required data is in request, must have valid Id for Player,
        # as well as weight, cost, and round information
        data = request.json
        id = data.get('playerId')
        weight = data.get('weight')
        cost = data.get('cost')
        solverOne = data.get('solverOne')
        solverTwo = data.get('solverTwo')
        solverThree = data.get('solverThree')
        solverFour = data.get('solverFour')

        architecture = data.get('architecture')
        round = data.get('round')
        score = data.get('score')
        # if score is none save it as -1
        if score is None:
            score = -1

        # Create cursor to perform SQL operations on VTMySQL DB
        cursor = db.cursor(pymysql.cursors.DictCursor)

        # Check that player exists
        response = _saveRoundOnce(cursor, id, round, 'ArmRoundResult',
            ('Grams', 'Cost', 'SolverOne', 'SolverTwo', 'SolverThree', 'SolverFour', 'Architecture', 'Score'),
            (str(weight), str(cost), solverOne, solverTwo, solverThree, solverFour, str(architecture), str(score)))
        db.commit()
        return jsonify(response)
    except Exception as e:
        print(e)
        return jsonify({"error": str(e)})
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            if db is not None:
                db.close()

# Retreives ALL Round Results to show aggregate results across all tournaments played before.
def allResults():
    try:
        db = None
        cursor = None
        db = get_game_connection()

        # Create cursor to perform SQL operations on VTMySQL DB
        cursor = db.cursor(pymysql.cursors.DictCursor)

        # Get all round results from Tournament Stages
        sqlString = "SELECT * FROM RoundResult JOIN PlayerBrief ON RoundResult.PlayerId = PlayerBrief.Id WHERE Round > 5"
        cursor.execute(sqlString)
        results = cursor.fetchall()

        #  pyodbc.Row objects are not json serializable so convert and coerce any values not serializable (like decimals) into strings
        # results = [tuple(row) for row in results] # Saves as a tuple, harder to read on FE
        # json_string = json.dumps(results, default=str)
        # Note: as of 04/2024 no longer using pyodbc, but leaving this as it converts all
        # properties to a lowercase first letter, which the FE expects.
        resultList = []
        for result in results:
            resultList.append({"id": result['Id'], "name": result['Name'], "color": result['Color'], "score": result['Score'], "round": result['Round'], "shots": result['Shots'], "cost": result['Cost'], "solverOne": result['SolverOne'], "solverTwo": result['SolverTwo'], "solverThree": result['SolverThree'], "architecture": result['Architecture'], "customPerformanceWeight": result['CustomPerformanceWeight']})

        # Now return all results
        return  jsonify({"results": resultList})
    except Exception as e:
        print(e)
        return jsonify({"error": str(e)})
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            if db is not None:
                db.close()

# Saves the result of a player playing free roam modules in the playground. includes shots, distance remaining to hole (up to 2 decimal places), solver used, and module selected, as well as the player's id
def freeRoamResult():
    try:
        db = None
        cursor = None
        db = get_game_connection()

        # Save player's results for a round in the tournament
        # First check that required data is in request, must have valid Id for Player,
        # as well as shot, cost, and round information
        data = request.json
        id = data.get('playerId')
        shots = data.get('shots')
        distance = data.get('distance')
        solver = data.get('solver')
        module = data.get('module')

        # Create cursor to perform SQL operations on VTMySQL DB
        cursor = db.cursor(pymysql.cursors.DictCursor)

        # Check that player exists
        sqlString = 'SELECT * FROM PlayerBrief WHERE Id = %s'
        sqlParams = (str(id),)
        cursor.execute(sqlString, sqlParams)
        player = cursor.fetchone()
        if player is None:
            return jsonify({"error": "Player not found"})

        # Now create new Free Roam Result and insert into its table
        sqlString = 'INSERT INTO FreeRoamResult (Shots, Distance, Solver, Module, PlayerId, TimeStamp) VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP())'
        sqlParams = (
            str(shots),
            str(distance),
            str(solver),
            str(module),
            str(id),
        )
        cursor.execute(sqlString, sqlParams)
        db.commit()

        return jsonify({"success": True})
    except Exception as e:
        print(e)
        return jsonify({"error": str(e)})
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            if db is not None:
                db.close()

# Saves the result of a player Free roam survey
# The number stored per module is for a solver as an int that can represent multiple solvers as follows:
# 0 -> None = Not Sure
# 1 -> Professional
# 2 -> Amateur
# 3 -> Specialist
# 4 -> Professional and Amateur
# 5 -> Professional and Specialist
# 6 -> Amateur and Specialist
# 7 -> Professional, Amateur, and Specialist (could be stored without not sure option in 3 bits!)
def freeRoamSurvey():
    try:
        db = None
        cursor = None
        db = get_game_connection()

        # Save player's results for a round in the tournament
        # First check that required data is in request, must have valid Id for Player,
        # as well as shot, cost, and round information
        data = request.json
        id = data.get('playerId')
        drive = data.get('drive')
        long = data.get('long')
        fairway = data.get('fairway')
        short = data.get('short')
        putt = data.get('putt')
        entireHole = data.get('entireHole')

        # Create cursor to perform SQL operations on VTMySQL DB
        cursor = db.cursor(pymysql.cursors.DictCursor)

        # Check that player exists
        sqlString = 'SELECT * FROM PlayerBrief WHERE Id = %s'
        sqlParams = (str(id),)
        cursor.execute(sqlString, sqlParams)
        player = cursor.fetchone()
        if player is None:
            return jsonify({"error": "Player not found"})

        # Now create new Free Roam Result and insert into its table
        sqlString = 'INSERT INTO FreeRoamSurvey (Drive, LongChoice, Fairway, Short, Putt, EntireHole, PlayerId) VALUES (%s, %s, %s, %s, %s, %s, %s)'
        sqlParams = (
            str(drive),
            str(long),
            str(fairway),
            str(short),
            str(putt),
            str(entireHole),
            str(id),
        )
        cursor.execute(sqlString, sqlParams)
        db.commit()

        return jsonify({"success": True})
    except Exception as e:
        print(e)
        return jsonify({"error": str(e)})
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            if db is not None:
                db.close()


# Save result of player playing onboarding or offboarding dice game
def diceResult():
    try:
        db = None
        cursor = None
        db = get_game_connection()

        # First check that required data is in request, must have valid Id for Player,
        # as well as required Die, whether it is onboarding, and the score.
        data = request.json
        id = data.get('playerId')
        diceResultId = data.get('diceResultId')
        score = data.get('score')
        onboarding = data.get('onboarding')
        if onboarding:
            onboarding = 1
        else:
            onboarding = 0
        d6 = data.get('d6')
        d8 = data.get('d8')
        d10 = data.get('d10')
        d12 = data.get('d12')
        d20 = data.get('d20')
        reasoning = data.get('reasoning')
        finalReasoning = data.get('finalReasoning')
        reasoning2 = data.get('reasoning2')
        reasoning3 = data.get('reasoning3')
        reasoning4 = data.get('reasoning4')
        reasoning5 = data.get('reasoning5')

        if d6 is None:
            d6 = 0
        if d8 is None:
            d8 = 0
        if d10 is None:
            d10 = 0
        if d12 is None:
            d12 = 0
        if d20 is None:
            d20 = 0

        # D6 int,
        # D8 int,
        # D10 int,
        # D12 int,
        # D20 int,
        # PlayerId varchar(255) FOREIGN KEY REFERENCES PlayerBrief(Id),
        # Onboarding bit,
        # Score int

        # Create cursor to perform SQL operations on VTMySQL DB
        cursor = db.cursor(pymysql.cursors.DictCursor)

        # Check that player exists
        sqlString = 'SELECT * FROM PlayerBrief WHERE Id = %s'
        sqlParams = (str(id),)
        cursor.execute(sqlString, sqlParams)
        player = cursor.fetchone()
        if player is None:
            return jsonify({"error": "Player not found"})

        # Final offboarding answers update the original record, so retrying a
        # timed-out request cannot create duplicate dice records.
        if diceResultId is not None:
            cursor.execute('SELECT Id FROM DiceResult WHERE Id = %s AND PlayerId = %s AND Onboarding = 0',
                           (diceResultId, str(id)))
            if cursor.fetchone() is None:
                return jsonify({"error": "Dice result not found"})
            cursor.execute('UPDATE DiceResult SET FinalReasoning = %s, Reasoning2 = %s, Reasoning3 = %s, Reasoning4 = %s, Reasoning5 = %s WHERE Id = %s AND PlayerId = %s AND Onboarding = 0',
                           (str(finalReasoning), str(reasoning2), str(reasoning3), str(reasoning4), str(reasoning5), diceResultId, str(id)))
            db.commit()
            return jsonify({"success": True, "diceResultId": diceResultId})

        # Now create new DiceResult and insert into its table
        sqlString = 'INSERT INTO DiceResult (D6, D8, D10, D12, D20, PlayerId, Onboarding, Score, Reasoning, FinalReasoning, Reasoning2, Reasoning3, Reasoning4, Reasoning5) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s,%s,%s, %s,%s)'
        sqlParams = (
            str(d6),
            str(d8),
            str(d10),
            str(d12),
            str(d20),
            str(id),
            onboarding,
            str(score),
            str(reasoning),
            str(finalReasoning),
            str(reasoning2),
            str(reasoning3),
            str(reasoning4),
            str(reasoning5),
        )
        cursor.execute(sqlString, sqlParams)
        resultId = cursor.lastrowid
        db.commit()

        return jsonify({"success": True, "diceResultId": resultId})
    except Exception as e:
        print(e)
        return jsonify({"error": str(e)})
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            if db is not None:
                db.close()
