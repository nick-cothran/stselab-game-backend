# Game regression tests

Run these tests only with disposable test data. The fast backend tests use an
in-memory SQLite adapter. They do not contact Railway or verify MySQL semantics.
The browser test runs the local frontend and intercepts its API calls.

## Fast suite

From Git Bash, starting in the workspace root:

```bash
cd backend &&
PYTHONPATH=load_tests/tests ./load_tests/.venv/Scripts/python.exe -B -m unittest \
  test_game_correctness test_game_workflow_regression test_mysql_game_integration \
  test_mysql_design_process_integration test_parameterized_queries \
  test_batched_queries test_guarded_polling test_connection_pool &&
cd ../frontend && npm test -- --watchAll=false --runInBand
```

The MySQL tests skip unless explicitly enabled. Backend `expected failure`
and frontend `skipped` results describe known issues, not passing fixes.
After fixing an issue, remove its `@known_issue` marker or change its frontend
`knownFailure` to `test`, then require it to pass in the regular suite. To see
the current failures, run the following separately; they currently exit nonzero:

```bash
cd backend
STSE_STRICT_REGRESSION=1 PYTHONPATH=load_tests/tests ./load_tests/.venv/Scripts/python.exe -B -m unittest -v test_game_correctness
```

```bash
cd frontend
REACT_APP_RUN_KNOWN_FAILURES=true npm test -- --watchAll=false --runInBand
```

## Local MySQL integration

Start a local MySQL server separately. The suite connects only to 127.0.0.1,
creates a random `stse_test_...` database, and drops that generated database
afterward. Use an account that can create and drop test databases. These tests
contain desired behavior assertions and some fail until the game bugs are fixed.
They should run in a separate Python process from the SQLite/Locust tests so
gevent monkey-patching does not affect their concurrency checks.

Install the optional test dependencies once:

```bash
cd backend
./load_tests/.venv/Scripts/python.exe -m pip install -r load_tests/requirements-pooling.txt
```

In the same Git Bash session, supply local credentials without putting the
password in shell history, then run the suite:

```bash
export STSE_TEST_MYSQL=1 STSE_TEST_MYSQL_USER=root
read -r -s -p 'Local MySQL password: ' STSE_TEST_MYSQL_PASSWORD; echo
export STSE_TEST_MYSQL_PASSWORD
PYTHONPATH=load_tests/tests ./load_tests/.venv/Scripts/python.exe -B -m unittest -v \
  test_mysql_game_integration test_mysql_design_process_integration
unset STSE_TEST_MYSQL_PASSWORD STSE_TEST_MYSQL_USER STSE_TEST_MYSQL
```

Set `STSE_TEST_MYSQL_PORT` if the local server uses a port other than 3306.
The game schema used by the test is built from the current SQL scripts. A
migration must also be tested separately against representative old data.

## Browser invitation smoke test

The browser test needs Playwright and a local Chrome or Playwright Chromium.
It pre-fills a synthetic profile, intercepts API requests, and blocks external
network access. It does not connect to Railway or a real database.

In one Git Bash terminal:

```bash
cd frontend
PORT=31998 BROWSER=none npm start
```

In another Git Bash terminal, from the workspace root, the bundled runtime on
this machine can be used as follows:

```bash
cd frontend
NODE_PATH='C:/Users/artiz/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules' \
STSE_TEST_CHROME='C:/Program Files/Google/Chrome/Application/chrome.exe' \
node --test browser-tests/invitation.cjs
```

Stop the frontend server with Ctrl+C afterward. This smoke test does not yet
exercise every round, real backend errors, or the database. Run a separate
multi-browser walkthrough and hosted load test before an experiment.
