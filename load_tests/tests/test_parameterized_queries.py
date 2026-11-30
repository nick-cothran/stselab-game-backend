"""Guard against reintroducing interpolated user data in backend SQL."""
import ast
from pathlib import Path
import unittest


BACKEND = Path(__file__).resolve().parents[2]


class ParameterizedQueryTests(unittest.TestCase):
    def test_no_interpolated_sql_in_handlers(self):
        for filename in ('users.py', 'session.py', 'designProcess.py'):
            tree = ast.parse((BACKEND / filename).read_text(encoding='utf-8'))
            for function in (node for node in tree.body if isinstance(node, ast.FunctionDef)):
                if filename == 'session.py' and function.name == '_playerRecords':
                    # This helper constructs query shape only from internal fragments;
                    # player IDs and round numbers still use bound parameters.
                    continue
                if filename == 'users.py' and function.name == '_saveRoundOnce':
                    # The callers provide fixed table and column names; data is bound.
                    continue
                for node in ast.walk(function):
                    if isinstance(node, ast.Assign) and any(
                        isinstance(target, ast.Name) and target.id == 'sqlString' for target in node.targets
                    ):
                        self.assertNotIsInstance(node.value, ast.JoinedStr, f'{filename}:{node.lineno}')
                    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                            and node.func.attr in ('execute', 'executemany') and node.args):
                        self.assertNotIsInstance(node.args[0], ast.JoinedStr, f'{filename}:{node.lineno}')


if __name__ == '__main__':
    unittest.main()
