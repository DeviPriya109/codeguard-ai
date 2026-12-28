"""Every check CodeGuard makes, with the text shown to the user."""

from dataclasses import dataclass
from enum import Enum


class Severity(Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

    @property
    def blocks_review(self) -> bool:
        return self in (Severity.CRITICAL, Severity.HIGH)


@dataclass(frozen=True)
class Rule:
    severity: Severity
    category: str
    title: str
    why: str
    fix: str


CRITICAL, HIGH, MEDIUM, LOW = Severity

# The key is stored in the database, so it must not be renamed.
RULES = {
    "SQL_INJECTION": Rule(CRITICAL, "Security", "SQL built from text",
        "A value joined into SQL can change the meaning of the query.",
        "Put a placeholder in the SQL and pass the value separately: execute(sql, [value])."),
    "COMMAND_INJECTION": Rule(CRITICAL, "Security", "Shell command built from text",
        "A value joined into a shell command can start another program.",
        "Use subprocess.run() with a list of arguments and without shell=True."),
    "HARDCODED_SECRET": Rule(CRITICAL, "Security", "Secret written in the code",
        "Anyone who can read the code or its history can use this secret.",
        "Read it from an environment variable, and replace the exposed one."),
    "CODE_EXECUTION": Rule(HIGH, "Security", "Text is run as code",
        "If any part of the text comes from a user, they can run anything on the server.",
        "Use ast.literal_eval() for data, or a dictionary that maps names to functions."),
    "UNSAFE_LOADING": Rule(HIGH, "Security", "Loading this data can run code",
        "pickle, marshal and yaml.load() can run code that is hidden in the data.",
        "Use JSON, or yaml.safe_load()."),
    "WEAK_CRYPTO": Rule(HIGH, "Security", "Outdated cryptography",
        "MD5, SHA-1, DES and ECB mode have known practical weaknesses.",
        "Use SHA-256 for checksums, Argon2 or bcrypt for passwords, and AES-GCM for encryption."),
    "INSECURE_RANDOM": Rule(HIGH, "Security", "Predictable random value",
        "The random module can be predicted, so a token made with it can be guessed.",
        "Use the secrets module, for example secrets.token_urlsafe()."),
    "TLS_DISABLED": Rule(HIGH, "Security", "Certificate check is off",
        "Someone on the network can pretend to be the server and read the traffic.",
        "Remove verify=False. For a private certificate, pass the path of its CA file."),

    "LITERAL_IDENTITY": Rule(HIGH, "Bug", "Value compared with \"is\"",
        "\"is\" checks for the same object, not an equal value, so the result can differ between runs.",
        "Use == or !=. Keep \"is\" for None."),
    "IGNORED_RESULT": Rule(HIGH, "Bug", "Result is thrown away",
        "Text never changes in Python. The method returns new text, and this code ignores it.",
        "Assign the result, for example: name = name.strip()"),
    "FORGOTTEN_RAISE": Rule(HIGH, "Bug", "Exception created but not raised",
        "Without \"raise\" the error is thrown away and the program continues.",
        "Add \"raise\" in front."),
    "CHANGED_WHILE_LOOPING": Rule(HIGH, "Bug", "Collection changes while it is looped over",
        "Lists skip items, and dictionaries and sets stop with an error.",
        "Loop over a copy, such as list(items), or build a new collection."),
    "UNCLOSED_RESOURCE": Rule(MEDIUM, "Bug", "Resource may stay open",
        "If an error happens first, this file or connection is not closed when you expect.",
        "Open it in a \"with\" statement."),
    "MUTABLE_DEFAULT": Rule(MEDIUM, "Bug", "Default value is shared between calls",
        "Python creates the list or dictionary once, so a change in one call is still there in the next.",
        "Use None as the default and create the value inside the function."),
    "SILENT_EXCEPT": Rule(MEDIUM, "Bug", "Every error silently ignored",
        "Even a typing mistake in this block leaves no trace, so the real cause is hard to find.",
        "Catch the exact exception, log it, or add a comment that says why it is safe to ignore."),

    "COMPLEX_FUNCTION": Rule(MEDIUM, "Maintainability", "Too many paths",
        "Each path needs its own test, and changes become risky.",
        "Move parts into named functions and return early."),
    "DEEP_NESTING": Rule(MEDIUM, "Maintainability", "Deeply nested code",
        "The reader must remember every condition above this point.",
        "Return early for special cases, or move the inner part into a function."),
    "BROAD_EXCEPT": Rule(LOW, "Maintainability", "Catches every exception",
        "This also hides programming errors such as a misspelled name.",
        "Catch only the exceptions you expect here."),
    "LONG_FUNCTION": Rule(LOW, "Maintainability", "Long function",
        "Long functions usually do several things at once.",
        "Split it into functions that each do one thing."),
    "MANY_PARAMETERS": Rule(LOW, "Maintainability", "Many parameters",
        "Callers can easily mix up the order.",
        "Group related values in a dataclass, or make them keyword-only with *."),
}


@dataclass(frozen=True)
class RawFinding:
    rule: str
    line: int
    message: str
