"""Each rule has code it must report and similar code it must leave alone."""

import pytest

from analysis.analyzer import analyze
from analysis.rules import RULES

REPORTED = {
    "SQL_INJECTION": [
        "db.execute(f'SELECT * FROM users WHERE id = {user_id}')",
        "db.execute('SELECT * FROM users WHERE id = ' + user_id)",
        "db.execute('DELETE FROM users WHERE id = %s' % user_id)",
        "db.execute('SELECT {}'.format(column))",
        "def find(name):\n    sql = f'select 1 from t where n = {name}'\n    return db.execute(sql)",
    ],
    "COMMAND_INJECTION": [
        "import os\nos.system('ping ' + host)",
        "from os import system\nsystem(f'ping {host}')",
        "import subprocess as sp\nsp.run(f'ping {host}', shell=True)",
    ],
    "HARDCODED_SECRET": [
        "DB_PASSWORD = 'summer-2024!'",
        "settings['api_key'] = 'a8f5f167f44f'",
        "connect(password='summer-2024!')",
        "config = {'secret': 'a8f5f167f44f'}",
    ],
    "CODE_EXECUTION": ["eval(expression)", "exec(open_file.read())"],
    "UNSAFE_LOADING": [
        "import pickle\npickle.loads(data)",
        "import yaml\nyaml.load(text)",
        "import yaml\nyaml.load(text, Loader=yaml.Loader)",
    ],
    "WEAK_CRYPTO": ["import hashlib\nhashlib.md5(data)", "from hashlib import sha1\nsha1(data)", "import hashlib\nhashlib.new('MD5')"],
    "INSECURE_RANDOM": ["import random\ntoken = random.randint(0, 9)", "import random\ndef make_otp():\n    return random.choice('123')"],
    "TLS_DISABLED": ["import requests\nrequests.get(url, verify=False)"],
    "LITERAL_IDENTITY": ["if name is 'admin': run()", "if 0 is not count: run()"],
    "IGNORED_RESULT": ["name.strip()"],
    "FORGOTTEN_RAISE": ["if age < 0:\n    ValueError('age')"],
    "CHANGED_WHILE_LOOPING": [
        "for item in items:\n    if item.old:\n        items.remove(item)",
        "for key in data:\n    del data[key]",
    ],
    "UNCLOSED_RESOURCE": [
        "text = open(path).read()",
        "def read(path):\n    f = open(path)\n    text = f.read()\n    f.close()\n    return text",
        "def read(path):\n    f = open(path)\n    for line in f:\n        print(line)",
    ],
    "MUTABLE_DEFAULT": ["def add(item, items=[]): pass", "def add(item, *, items=dict()): pass"],
    "SILENT_EXCEPT": ["try: run()\nexcept Exception: pass", "try: run()\nexcept: ..."],
    "COMPLEX_FUNCTION": ["def f(x):\n" + "    if x: run()\n" * 15],
    "DEEP_NESTING": ["def f(x):\n    if x:\n     for a in x:\n      while a:\n       with a:\n        if a: run()"],
    "BROAD_EXCEPT": ["try: run()\nexcept Exception: result = None"],
    "LONG_FUNCTION": ["def f():\n" + "    run()\n" * 60],
    "MANY_PARAMETERS": ["def f(a, b, c, d, e, f, g): pass"],
}

NOT_REPORTED = [
    "db.execute('SELECT * FROM users WHERE id = %s', [user_id])",
    "db.execute(f'SELECT * FROM {TABLE_NAME}')",  # a constant in the code
    "db.execute('SELECT a ' + 'FROM b')",
    "task.execute(f'Hello {name}')",
    "import subprocess\nsubprocess.run(['ping', host])",
    "import os\nos.system('clear')",
    "PASSWORD_FIELD = 'password'",
    "password = os.environ['DB_PASSWORD']",
    "password = ''",
    "help = {'password': 'At least 8 characters'}",
    "secret = 'CHANGE_ME_TODO'",
    "model.eval()",
    "eval('1 + 1')",
    "import yaml\nyaml.load(text, Loader=yaml.SafeLoader)",
    "from ruamel.yaml import YAML\nyaml = YAML(typ='safe')\nyaml.load(text)",
    "import hashlib\nhashlib.md5(data, usedforsecurity=False)",
    "import random\nhotpath = random.random()",
    "import random\ntoken = random.SystemRandom()",
    "requests.get(url, verify='/etc/ca.pem')",
    "if value is None or value is True: run()",
    "name = name.strip()",
    "raise ValueError('age')",
    "for item in items:\n    if item.old:\n        items.remove(item)\n        break",
    "for item in list(items):\n    items.remove(item)",
    "with open(path) as f: f.read()",
    "def make(path):\n    f = open(path)\n    return f",
    "def read(path):\n    f = open(path)\n    try:\n        return f.read()\n    finally:\n        f.close()",
    "def add(item, items=(), name=None): pass",
    "try: run()\nexcept Exception:\n    pass  # the cache is optional",
    "try: run()\nexcept KeyError: pass",
    "try: run()\nexcept Exception:\n    log.exception('failed')",
    "try: run()\nexcept Exception as e:\n    raise AppError() from e",
    "def f(x):\n" + "".join(f"    {'if' if i == 0 else 'elif'} x == {i}: run()\n" for i in range(10)),  # elif adds no nesting
    "def f(self, a, b, c, d, e, f, *, g, h): pass",
]


def rules_in(code: str) -> set[str]:
    return {f.rule for f in analyze(code).findings}


def test_every_rule_has_an_example():
    assert REPORTED.keys() == RULES.keys()


@pytest.mark.parametrize(("rule", "code"), [(rule, code) for rule, examples in REPORTED.items() for code in examples])
def test_reports_only_the_expected_rule(rule, code):
    assert rules_in(code) == {rule}


@pytest.mark.parametrize("code", NOT_REPORTED)
def test_leaves_correct_code_alone(code):
    assert rules_in(code) == set()


def test_message_does_not_repeat_the_secret():
    [finding] = analyze("API_KEY = 'a8f5f167f44f'").findings
    assert "a8f5f167f44f" not in finding.message


@pytest.mark.parametrize("text", ["def broken(:", "public class A {}", "x = 1\0", "(" * 5000 + ")" * 5000, "x = " + "-" * 200_000 + "1"])
def test_text_that_cannot_be_parsed_is_not_an_error(text):
    assert analyze(text) is None


def test_very_long_expressions_are_handled():
    analyze("x = " + " + ".join(["a"] * 3000))
    analyze("x = a" + ".b" * 3000)
