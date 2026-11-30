from flask import jsonify, request
from environmentSecrets import VT_MYSQL_HOST, VT_MYSQL_DESIGN_PROCESS_DB, VT_MYSQL_USER, VT_MYSQL_PASSWORD, VT_MYSQL_PORT, VT_MYSQL_PASSWORD_SALT
import pymysql
import pymysql.cursors
import hashlib


# helper function to hash and salt passwords
def hashPassword(password):
    # salt is included in secrets file, if changed would need to manually update admin password in db. 
    salt = VT_MYSQL_PASSWORD_SALT
    combinedString = salt + password
    encoded = combinedString.encode()
    hashResult = hashlib.sha512( encoded ).hexdigest()
    return str(hashResult)

# Preserve the legacy password transformation for existing administrator hashes.
def _legacyAdminPassword(password):
    return str(password).replace("'", "''").replace(";", "").replace("--", "- -")


# write personal info to db (hash and salt pw)
def saveNewUser():
    try:

        db = None
        cursor = None
        db = pymysql.connections.Connection(host=VT_MYSQL_HOST, user=VT_MYSQL_USER, password=VT_MYSQL_PASSWORD, database=VT_MYSQL_DESIGN_PROCESS_DB, port=int(VT_MYSQL_PORT))

        progress = "Start of function"

        print(progress)
        
        data = request.json
        email = data.get('email')
        password = data.get('password')
        gender = data.get('gender')
        age = data.get('age')
        ethnicity = data.get('ethnicity')
        employer = data.get('employer')
        team = data.get('team')
        title = data.get('title')
        bachelorsEducation = data.get('bachelorsEducation')
        mastersEducation = data.get('mastersEducation')
        doctorateEducation = data.get('doctorateEducation')
        otherEducation = data.get('otherEducation')
        otherEducationName = data.get('otherEducationName')
        aerodynamicsSpecialization = data.get('aerodynamicsSpecialization')
        computerScienceSpecialization = data.get('computerScienceSpecialization')
        electricalEngineeringSpecialization = data.get('electricalEngineeringSpecialization')
        electromagneticsSpecialization = data.get('electromagneticsSpecialization')
        environmentalTestingSpecialization = data.get('environmentalTestingSpecialization')
        logisticsSpecialization = data.get('logisticsSpecialization')
        manufacturingSpecialization = data.get('manufacturingSpecialization')
        mechanicalDesignSpecialization = data.get('mechanicalDesignSpecialization')
        operationsResearchSpecialization = data.get('operationsResearchSpecialization')
        projectManagementSpecialization = data.get('projectManagementSpecialization')
        systemsEngineeringSpecialization = data.get('systemsEngineeringSpecialization')
        structuralAnalysisSpecialization = data.get('structuralAnalysisSpecialization')
        threatAnalysisSpecialization = data.get('threatAnalysisSpecialization')
        otherSpecializationName = data.get('otherSpecializationName')
        otherSpecialization = data.get('otherSpecialization')
        shipyardAgency = data.get('shipyardAgency')
        navseaAgency = data.get('navseaAgency')
        nswcDahlgrenAgency = data.get('nswcDahlgrenAgency')
        nswcCarderockAgency = data.get('nswcCarderockAgency')
        opnavAgency = data.get('opnavAgency')
        pentagonAgency = data.get('pentagonAgency')
        otherNswcAgencyName = data.get('otherNswcAgencyName')
        otherAgency = data.get('otherAgency')
        riskAnalysisExperience = data.get('riskAnalysisExperience')
        supplierExperience = data.get('supplierExperience')
        projectContextFamiliarity = data.get('projectContextFamiliarity')
        navyPlatformFamiliarity = data.get('navyPlatformFamiliarity')
        designChangeCharacteristicsFamiliarity = data.get('designChangeCharacteristicsFamiliarity')
        joinedProjectDate = data.get('joinedProjectDate')

        
        progress = "got params"
        print(progress)
        
        # Create connection to VT MySQL Database
        cursor = db.cursor(pymysql.cursors.DictCursor)

        progress = "got cursor"
        print(progress)

        sqlString = 'INSERT INTO User (Email, Gender, Age, Ethnicity, Employer, Team, Title, BachelorsEducation, MastersEducation, DoctorateEducation, OtherEducation, OtherEducationName, AerodynamicsSpecialization, ComputerScienceSpecialization, ElectricalEngineeringSpecialization, ElectromagneticsSpecialization, EnvironmentalTestingSpecialization, LogisticsSpecialization, ManufacturingSpecialization, MechanicalDesignSpecialization, OperationsResearchSpecialization, ProjectManagementSpecialization, SystemsEngineeringSpecialization, StructuralAnalysisSpecialization, ThreatAnalysisSpecialization, OtherSpecializationName, OtherSpecialization, ShipyardAgency, NavseaAgency, NswcDahlgrenAgency, NswcCarderockAgency, OpnavAgency, PentagonAgency, OtherNswcAgencyName, OtherAgency, RiskAnalysisExperience, SupplierExperience, ProjectContextFamiliarity, NavyPlatformFamiliarity, DesignChangeCharacteristicsFamiliarity, JoinedProjectDate ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)'
        sqlParams = (
            str(email),
            str(gender),
            str(age),
            str(ethnicity),
            str(employer),
            str(team),
            str(title),
            str(bachelorsEducation),
            str(mastersEducation),
            str(doctorateEducation),
            str(otherEducation),
            str(otherEducationName),
            str(aerodynamicsSpecialization),
            str(computerScienceSpecialization),
            str(electricalEngineeringSpecialization),
            str(electromagneticsSpecialization),
            str(environmentalTestingSpecialization),
            str(logisticsSpecialization),
            str(manufacturingSpecialization),
            str(mechanicalDesignSpecialization),
            str(operationsResearchSpecialization),
            str(projectManagementSpecialization),
            str(systemsEngineeringSpecialization),
            str(structuralAnalysisSpecialization),
            str(threatAnalysisSpecialization),
            str(otherSpecializationName),
            str(otherSpecialization),
            str(shipyardAgency),
            str(navseaAgency),
            str(nswcDahlgrenAgency),
            str(nswcCarderockAgency),
            str(opnavAgency),
            str(pentagonAgency),
            str(otherNswcAgencyName),
            str(otherAgency),
            str(riskAnalysisExperience),
            str(supplierExperience),
            str(projectContextFamiliarity),
            str(navyPlatformFamiliarity),
            str(designChangeCharacteristicsFamiliarity),
            str(joinedProjectDate),
        )

        
        progress = "made sqlstring: " + sqlString
        print(progress)

        cursor.execute(sqlString, sqlParams)

        progress = "executed sqlstring"
        print(progress)

        db.commit()

        progress = "committed"
        print(progress)

        return jsonify({"success": True})

    except Exception as e:
        print(e)
        return jsonify({"success": False, "exception": str(e), "progress": progress})
    
    finally:
        if (cursor != None):
            cursor.close()
        if (db != None):
            db.close()

# write a set of records to db under one measurement period
def saveNewMeasurementPeriod():
    try:

        db = None
        cursor = None

        db = pymysql.connections.Connection(
            host=VT_MYSQL_HOST,
            user=VT_MYSQL_USER,
            password=VT_MYSQL_PASSWORD,
            database=VT_MYSQL_DESIGN_PROCESS_DB,
            port=int(VT_MYSQL_PORT)
        )

        data = request.json
        activities = data.get('activities')
        email = data.get('email')
        startDate = data.get('startDate')
        endDate = data.get('endDate')
        entered = data.get('entered')
        totalDuration = data.get('totalDuration')
        duplicateDateDecision = data.get('duplicateDateDecision')

        # Create connection to VT MySQL Database
        cursor = db.cursor(pymysql.cursors.DictCursor)

        # Check that user exists
        sqlString = 'SELECT * FROM User WHERE Email = %s'
        sqlParams = (str(email),)
        cursor.execute(sqlString, sqlParams)
        user = cursor.fetchone()
        if user is None:
            return jsonify({"error": "User not found"})
        
        # IF record is a duplicate, then duplicate date decision will be '1' to add the activities to the existing record, or '2' to overwrite the existing record. A '0' indicates it is not a duplicate.
        if duplicateDateDecision == 1:
            # Get the existing measurement period
            # need to get id of measurement period to insert into activity record
            sqlString = 'SELECT * FROM MeasurementPeriod WHERE Email = %s AND StartDate = %s AND EndDate = %s'
            sqlParams = (str(email), str(startDate), str(endDate))
            cursor.execute(sqlString, sqlParams)
            existingMeasurementPeriod = cursor.fetchone()
            if existingMeasurementPeriod is None:
                return jsonify({"error": "No existing measurement period found for this date range"})
            
            # Update measurement period with the sum of the new total duration and the existing total duration
            newTotalDuration = int(existingMeasurementPeriod['TotalDuration']) + int(totalDuration)
            sqlString = 'UPDATE MeasurementPeriod SET TotalDuration = %s WHERE Id = %s'
            sqlParams = (str(newTotalDuration), str(existingMeasurementPeriod['Id']))
            cursor.execute(sqlString, sqlParams)
            db.commit()
            
            # Now save all of the new activities to the same old measurement period
            numberOfActivities = 0
            for rawActivity in activities:
                activity = rawActivity
                q1 = activity.get('question1', None)
                q2 = activity.get('question2', None)
                q3 = activity.get('question3', None)
                q4 = activity.get('question4', None)
                sqlString = 'INSERT INTO ActivityRecord (MeasurementPeriod, Type, Duration, Question1, Question2, Question3, Question4) VALUES (%s, %s, %s, %s, %s, %s, %s)'
                sqlParams = (
                    str(existingMeasurementPeriod['Id']),
                    str(activity['type']),
                    str(activity['duration']),
                    str(q1),
                    str(q2),
                    str(q3),
                    str(q4),
                )
                cursor.execute(sqlString, sqlParams)
                db.commit()
                numberOfActivities += 1

            return jsonify({"success": True, "number-of-activities": numberOfActivities})

        elif duplicateDateDecision == 2:
            # Delete the existing measurement period and all associated activity records, then add the new ones. Will have to delete
            # activities first as cascading delete is not set up
            sqlString = 'SELECT Id FROM MeasurementPeriod WHERE Email = %s AND StartDate = %s AND EndDate = %s'
            sqlParams = (str(email), str(startDate), str(endDate))
            cursor.execute(sqlString, sqlParams)
            existingMeasurementPeriod = cursor.fetchone()
            if existingMeasurementPeriod is None:
                return jsonify({"error": "No existing measurement period found for this date range"})
            existingMeasurementPeriodId = existingMeasurementPeriod['Id']
            sqlString = 'DELETE FROM ActivityRecord WHERE MeasurementPeriod = %s'
            sqlParams = (str(existingMeasurementPeriodId),)
            cursor.execute(sqlString, sqlParams)
            db.commit()
            sqlString = 'DELETE FROM MeasurementPeriod WHERE Id = %s'
            sqlParams = (str(existingMeasurementPeriodId),)
            cursor.execute(sqlString, sqlParams)

            # Now save all of the new info
            sqlString = 'INSERT INTO MeasurementPeriod (Email, StartDate, EndDate, Entered, TotalDuration) VALUES (%s, %s, %s, %s, %s)'
            sqlParams = (
                str(email),
                str(startDate),
                str(endDate),
                str(entered),
                str(totalDuration),
            )
            cursor.execute(sqlString, sqlParams)
            db.commit()
                
            # need to get id of measurement period to insert into activity record
            sqlString = "SELECT LAST_INSERT_ID()"
            cursor.execute(sqlString)
            newMeasurementPeriod = cursor.fetchone()
            db.commit()

            numberOfActivities = 0
            for rawActivity in activities:
                activity = rawActivity
                q1 = activity.get('question1', None)
                q2 = activity.get('question2', None)
                q3 = activity.get('question3', None)
                q4 = activity.get('question4', None)
                sqlString = 'INSERT INTO ActivityRecord (MeasurementPeriod, Type, Duration, Question1, Question2, Question3, Question4) VALUES (%s, %s, %s, %s, %s, %s, %s)'
                sqlParams = (
                    str(newMeasurementPeriod['LAST_INSERT_ID()']),
                    str(activity['type']),
                    str(activity['duration']),
                    str(q1),
                    str(q2),
                    str(q3),
                    str(q4),
                )
                cursor.execute(sqlString, sqlParams)
                db.commit()
                numberOfActivities += 1

            return jsonify({"success": True, "number-of-activities": numberOfActivities})

        else:
            # Just save the new info
            # Now create new Measurement Period and insert into its table
            sqlString = 'INSERT INTO MeasurementPeriod (Email, StartDate, EndDate, Entered, TotalDuration) VALUES (%s, %s, %s, %s, %s)'
            sqlParams = (
                str(email),
                str(startDate),
                str(endDate),
                str(entered),
                str(totalDuration),
            )
            cursor.execute(sqlString, sqlParams)
            db.commit()
                
            # need to get id of measurement period to insert into activity record
            sqlString = "SELECT LAST_INSERT_ID()"
            cursor.execute(sqlString)
            newMeasurementPeriod = cursor.fetchone()
            db.commit()

            numberOfActivities = 0
            for rawActivity in activities:
                activity = rawActivity
                q1 = activity.get('question1', None)
                q2 = activity.get('question2', None)
                q3 = activity.get('question3', None)
                q4 = activity.get('question4', None)
                sqlString = 'INSERT INTO ActivityRecord (MeasurementPeriod, Type, Duration, Question1, Question2, Question3, Question4) VALUES (%s, %s, %s, %s, %s, %s, %s)'
                sqlParams = (
                    str(newMeasurementPeriod['LAST_INSERT_ID()']),
                    str(activity['type']),
                    str(activity['duration']),
                    str(q1),
                    str(q2),
                    str(q3),
                    str(q4),
                )
                cursor.execute(sqlString, sqlParams)
                db.commit()
                numberOfActivities += 1

            return jsonify({"success": True, "number-of-activities": numberOfActivities})

    except Exception as e:
        print(e)
        return jsonify({"success": False, "exception": str(e)})
    finally:
        if (cursor != None):
            cursor.close()
        if (db != None):
            db.close()

# check that email already exists, if not give pop-up that sends user to sign up page. 
def checkEmailExists():
    try:
        db = None
        cursor = None

        db = pymysql.connections.Connection(
            host=VT_MYSQL_HOST,
            user=VT_MYSQL_USER,
            password=VT_MYSQL_PASSWORD,
            database=VT_MYSQL_DESIGN_PROCESS_DB,
            port=int(VT_MYSQL_PORT)
        )
        
        data = request.json

        email = data.get('email')

        cursor = db.cursor(pymysql.cursors.DictCursor)
        sqlString = 'SELECT * FROM User WHERE Email = %s'
        sqlParams = (str(email),)
        cursor.execute(sqlString, sqlParams)
        user = cursor.fetchone()
        if user is None:
            return jsonify({"success": False, "error": "User not found"})
        return jsonify({"success": True})
    except Exception as e:
        print(e)
        return jsonify({"success": False, "exception": str(e)})    
    finally:
        if (cursor != None):
            cursor.close()
        if (db != None):
            db.close()

# ADMIN FUNCTIONS

# Verify admin credentials
def checkAdminCredentials(email, password = None, token = None):
    try:
        db = None
        cursor = None

        db = pymysql.connections.Connection(
            host=VT_MYSQL_HOST,
            user=VT_MYSQL_USER,
            password=VT_MYSQL_PASSWORD,
            database=VT_MYSQL_DESIGN_PROCESS_DB,
            port=int(VT_MYSQL_PORT)
        )

        # TODO could create a list of admin usernames / emails, but for now it will be hardcoded to just 'admin'
        if email != 'admin':
            return False
        
        hashedPassword = None
        if token:
            hashedPassword = token
        elif password:
            hashedPassword = hashPassword(password)
        else:
            return False
        
        cursor = db.cursor(pymysql.cursors.DictCursor)
        sqlString = 'SELECT * FROM User WHERE Email = %s AND Password = %s'
        sqlParams = (str(email), str(hashedPassword))
        cursor.execute(sqlString, sqlParams)
        user = cursor.fetchone()
        if user is None:
            return False
        return hashedPassword  
    except Exception as e:
        print(e)
        return False
    finally:
        if (cursor != None):
            cursor.close()
        if (db != None):
            db.close()
            
# check admin login matches 
def checkLogin():
    try:
        data = request.json
        email = data.get('email')
        password = _legacyAdminPassword(data['password']) if 'password' in data else None
        adminHashPassword = checkAdminCredentials(email, password=password)
        if not adminHashPassword:
            return jsonify({"success": False, "error": "Invalid Admin Credentials"})
        else: 
            return jsonify({"success": True, "token": adminHashPassword})
    except Exception as e:
        print(e)
        return jsonify({"success": False, "exception": str(e)})    
    
# retreive detiled user information from db
def getUserDetails():
    try:
        db = None
        cursor = None

        data = request.json
        if not checkAdminCredentials(email=data.get('adminEmail'), token=data.get('token')):
            return jsonify({"success": False, "error": "Invalid Admin Credentials"})
        
        db = pymysql.connections.Connection(host=VT_MYSQL_HOST, user=VT_MYSQL_USER, password=VT_MYSQL_PASSWORD, database=VT_MYSQL_DESIGN_PROCESS_DB, port=int(VT_MYSQL_PORT))
        cursor = db.cursor(pymysql.cursors.DictCursor)

        cursor.execute('SELECT * FROM User WHERE Email = %s', (str(data.get('email')),))
        records = cursor.fetchone()
        return jsonify({"success": True, "data": records})
    except Exception as e:
        print(e)
        return jsonify({"success": False, "exception": str(e)})    
    finally:
        if (cursor != None):
            cursor.close()
        if (db != None):
            db.close()

# retreive all activity records from db
def getAllActivityRecords():
    try:
        db = None
        cursor = None

        data = request.json
        if not checkAdminCredentials(email=data.get('adminEmail'), token=data.get('token')):
            return jsonify({"success": False, "error": "Invalid Admin Credentials"})

        db = pymysql.connections.Connection(host=VT_MYSQL_HOST, user=VT_MYSQL_USER, password=VT_MYSQL_PASSWORD, database=VT_MYSQL_DESIGN_PROCESS_DB, port=int(VT_MYSQL_PORT))
        cursor = db.cursor(pymysql.cursors.DictCursor)

        cursor.execute('SELECT * FROM ActivityRecord')
        records = cursor.fetchall()
        return jsonify({"success": True, "data": records})
    except Exception as e:
        print(e)
        return jsonify({"success": False, "exception": str(e)})    
    finally:
        if (cursor != None):
            cursor.close()
        if (db != None):
            db.close()
    
# retreive all activity records for a specified measurement period from db
def getActivityRecordsForPeriod():
    try:
        db = None
        cursor = None

        data = request.json
        if not checkAdminCredentials(email=data.get('adminEmail'), token=data.get('token')):
            return jsonify({"success": False, "error": "Invalid Admin Credentials"})

        db = pymysql.connections.Connection(host=VT_MYSQL_HOST, user=VT_MYSQL_USER, password=VT_MYSQL_PASSWORD, database=VT_MYSQL_DESIGN_PROCESS_DB, port=int(VT_MYSQL_PORT))
        cursor = db.cursor(pymysql.cursors.DictCursor)

        cursor.execute('SELECT * FROM ActivityRecord WHERE MeasurementPeriod = %s', (str(data.get('measurementPeriod')),))
        records = cursor.fetchall()

        return jsonify({"success": True, "data": records})
    except Exception as e:
        print(e)
        return jsonify({"success": False, "exception": str(e)})    
    finally:
        if (cursor != None):
            cursor.close()
        if (db != None):
            db.close()
    
# retreive all measurement periods from db
def getAllMeasurementPeriods():
    try:
        db = None
        cursor = None

        data = request.json
        if not checkAdminCredentials(email=data.get('adminEmail'), token=data.get('token')):
            return jsonify({"success": False, "error": "Invalid Admin Credentials"})

        db = pymysql.connections.Connection(host=VT_MYSQL_HOST, user=VT_MYSQL_USER, password=VT_MYSQL_PASSWORD, database=VT_MYSQL_DESIGN_PROCESS_DB, port=int(VT_MYSQL_PORT))
        cursor = db.cursor(pymysql.cursors.DictCursor)

        cursor.execute('SELECT * FROM MeasurementPeriod')
        records = cursor.fetchall()
        return jsonify({"success": True, "data": records})
    except Exception as e:
        print(e)
        return jsonify({"success": False, "exception": str(e)})    
    finally:
        if (cursor != None):
            cursor.close()
        if (db != None):
            db.close()

# retreive all measurement periods for a specified user from db
def getAllMeasurementPeriodsForUser():
    try: 
        db = None
        cursor = None

        data = request.json
        if not checkAdminCredentials(email=data.get('adminEmail'), token=data.get('token')):
            return jsonify({"success": False, "error": "Invalid Admin Credentials"})
        
        db = pymysql.connections.Connection(host=VT_MYSQL_HOST, user=VT_MYSQL_USER, password=VT_MYSQL_PASSWORD, database=VT_MYSQL_DESIGN_PROCESS_DB, port=int(VT_MYSQL_PORT))
        cursor = db.cursor(pymysql.cursors.DictCursor)

        cursor.execute('SELECT * FROM MeasurementPeriod WHERE Email = %s', (str(data.get('email')),))
        records = cursor.fetchall()

        return jsonify({"success": True, "data": records})
    except Exception as e:
        print(e)
        return jsonify({"success": False, "exception": str(e)})    
    finally:
        if (cursor != None):
            cursor.close()
        if (db != None):
            db.close()

# retreive all user records from db
def getAllUserRecords():
    try:
        db = None
        cursor = None

        data = request.json
        if not checkAdminCredentials(email=data.get('adminEmail'), token=data.get('token')):
            return jsonify({"success": False, "error": "Invalid Admin Credentials"})

        db = pymysql.connections.Connection(host=VT_MYSQL_HOST, user=VT_MYSQL_USER, password=VT_MYSQL_PASSWORD, database=VT_MYSQL_DESIGN_PROCESS_DB, port=int(VT_MYSQL_PORT))
        cursor = db.cursor(pymysql.cursors.DictCursor)

        # TODO may want to apply a join / filter to only get users with at least one measurement period?
        cursor.execute('SELECT Email, JoinedProjectDate, LeftProjectDate FROM User')
        users = cursor.fetchall()
        # For each user, pull all measurement periods and calculate latest, total hours, and total number of periods
        finalUsers = []
        for user in users:
            # add email, joined project date, and left project date to finalUsers in lowercase
            newUser = {'email': user['Email'], 'joinedProjectDate': user['JoinedProjectDate'], 'leftProjectDate': user['LeftProjectDate']}
            cursor.execute('SELECT * FROM MeasurementPeriod WHERE Email = %s', (str(user['Email']),))
            periods = cursor.fetchall()
            newUser['numberOfPeriods'] = len(periods)
            totalHoursForUser = 0
            newUser['lastRecordedPeriodEndDate'] = None
            newUser['lastRecordedPeriodStartDate'] = None
            for period in periods:
                # TotalDuration avoids fetching each individual activity.
                # activities = cursor.fetchall()
                # for activity in activities:
                #     user['totalHours'] += activity['Duration']
                if newUser['lastRecordedPeriodEndDate'] is None or period['EndDate'] > newUser['lastRecordedPeriodEndDate']:
                    newUser['lastRecordedPeriodEndDate'] = period['EndDate']
                    newUser['lastRecordedPeriodStartDate'] = period['StartDate']
                if period['TotalDuration']:
                    totalHoursForUser += period['TotalDuration']
            newUser['totalHoursRecorded'] = totalHoursForUser
            finalUsers.append(newUser)

        return jsonify({"success": True, "data": finalUsers})
    except Exception as e:
        print(e)
        return jsonify({"success": False, "exception": str(e)})    
    finally:
        if (cursor != None):
            cursor.close()
        if (db != None):
            db.close()

# Used for time view on the admin dashboard. Gives all measurement periods in a specific date range based on start date,
# and only shows records with totalDuration filled in ( > 0). Front end will group the values by email to display in a table view.
def getMeasurementPeriodsInRange():
    try:
        db = None
        cursor = None

        data = request.json
        if not checkAdminCredentials(email=data.get('adminEmail'), token=data.get('token')):
            return jsonify({"success": False, "error": "Invalid Admin Credentials"})
        
        db = pymysql.connections.Connection(host=VT_MYSQL_HOST, user=VT_MYSQL_USER, password=VT_MYSQL_PASSWORD, database=VT_MYSQL_DESIGN_PROCESS_DB, port=int(VT_MYSQL_PORT))
        cursor = db.cursor(pymysql.cursors.DictCursor)

        earliestStartDate = data.get('earliestStartDate')
        latestStartDate = data.get('latestStartDate')

        cursor.execute('SELECT * FROM MeasurementPeriod WHERE TotalDuration > 0 AND StartDate >= %s AND StartDate <= %s', (str(earliestStartDate), str(latestStartDate)))

        records = cursor.fetchall()

        return jsonify({"success": True, "data": records})
    except Exception as e:
        print(e)
        return jsonify({"success": False, "exception": str(e)})    
    finally:
        if (cursor != None):
            cursor.close()
        if (db != None):
            db.close()





def exitSurvey ():
    try:
        db = None
        cursor = None

        data = request.json
        
        db = pymysql.connections.Connection(host=VT_MYSQL_HOST, user=VT_MYSQL_USER, password=VT_MYSQL_PASSWORD, database=VT_MYSQL_DESIGN_PROCESS_DB, port=int(VT_MYSQL_PORT))
        cursor = db.cursor(pymysql.cursors.DictCursor)
    
        name = data.get("name")
        email = data.get("email")

        sqlString = 'INSERT INTO ExitSurvey (Username, Email) VALUES (%s, %s)'
        sqlParams = (str(name), str(email))
        cursor.execute(sqlString, sqlParams)
        db.commit()

        return jsonify({"success": True, "message": "good job"})
    except Exception as e:
        print(e)
        return jsonify({"success": False, "exception": str(e)})    
    finally:
        if (cursor != None):
            cursor.close()
        if (db != None):
            db.close()






# check if user already has a measurement period for the current date range
def checkDuplicateMeasurementPeriod():
    try:
        db = None
        cursor = None

        data = request.json

        db = pymysql.connections.Connection(host=VT_MYSQL_HOST, user=VT_MYSQL_USER, password=VT_MYSQL_PASSWORD, database=VT_MYSQL_DESIGN_PROCESS_DB, port=int(VT_MYSQL_PORT))
        cursor = db.cursor(pymysql.cursors.DictCursor)

        email = data.get('email')
        startDate = data.get('startDate')
        endDate = data.get('endDate')

        cursor.execute('SELECT * FROM MeasurementPeriod WHERE Email = %s AND StartDate = %s AND EndDate = %s', (str(email), str(startDate), str(endDate)))
        existingRecord = cursor.fetchone()

        isDuplicate = False
        if existingRecord:
            isDuplicate = True

        return jsonify({"success": True, "isDuplicate": isDuplicate})
    except Exception as e:
        print(e)
        return jsonify({"success": False, "exception": str(e)})    
    finally:
        if (cursor != None):
            cursor.close()
        if (db != None):
            db.close()

# Save to database the date that a user is leaving the project
def leaveProject():
    try:
        db = None
        cursor = None

        data = request.json

        db = pymysql.connections.Connection(host=VT_MYSQL_HOST, user=VT_MYSQL_USER, password=VT_MYSQL_PASSWORD, database=VT_MYSQL_DESIGN_PROCESS_DB, port=int(VT_MYSQL_PORT))
        cursor = db.cursor(pymysql.cursors.DictCursor)

        email = data.get('email')
        leaveProjectDate = data.get('leaveProjectDate')

        cursor.execute('UPDATE User SET LeftProjectDate = %s WHERE Email = %s', (str(leaveProjectDate), str(email)))
        db.commit()

        return jsonify({"success": True})
    except Exception as e:
        print(e)
        return jsonify({"success": False, "exception": str(e)})    
    finally:
        if (cursor != None):
            cursor.close()
        if (db != None):
            db.close()



'''
Using pymysql cursor:
cursor = db.cursor(pymysql.cursors.DictCursor)
sqlString = "SELECT * FROM User WHERE Email = %s AND Password = %s"
cursor.execute(sqlString, (variable, variable2))
oneValue = cursor.fetchone()
allValues = cursor.fetchall()
db.commit() # This will persist changes if inputing / manipulating db and not just grabbing a value
'''
