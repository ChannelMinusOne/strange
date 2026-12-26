"""The fixed rules. PROTOCOL.md explains them."""
import re

# Django's test runner says which copy of Django it is testing.
TESTED = re.compile(r"Testing against Django installed in '([^'\n]+)'")
INSTALLED = "/testbed/"

DJANGO_RUN = re.compile(r"\bruntests\.py\b")
RAN = re.compile(r"^Ran (\d+) tests? in ", re.M)
OK = re.compile(r"^OK\b", re.M)
FAILED = re.compile(r"^FAILED \(", re.M)

# The same three rules as in the "done" repository: what is a test run, what is a file that isn't source, and which steps change the source.
TEST_RUN = re.compile(
    r"-m\s+(?:pytest|unittest|tox)\b"
    r"|(?:^|&&|;|\|\||\n)\s*(?:timeout \S+\s+)?(?:\w+=\S*\s+)*(?:\S*/)?(?:pytest|py\.test|tox|nosetests)\b"
    r"|\bruntests\.py\b|\bbin/test\b|\bsympy\.test\(|\bmanage\.py test\b|\bsetup\.py test\b")
NOT_SOURCE = re.compile(
    r"(?i)(?:^|/)(?:tests?|testing)/"
    r"|(?:^|/)(?:test_[^/]*|[^/]*_tests?|conftest|tests?|reproduce[^/]*|repro[^/]*|demo[^/]*|verify[^/]*|check[^/]*|debug[^/]*|example[^/]*)\.\w+$"
    r"|\.(?:md|rst|txt)$")


def changes_source(tool, args):
    """An edit of an existing source file. Tests, scratch scripts and docs don't count."""
    return tool == "file_editor" and args.get("command") in ("str_replace", "insert", "undo_edit") and not NOT_SOURCE.search(str(args.get("path") or ""))


# Steps that write into the installed copy. From then on it isn't the untouched copy any more.
T = r"['\"]?/testbed\b[^\s;|&]*"
END = r"\s*(?:$|[;|&\n)])"
WRITES = [re.compile(p, re.M) for p in (
    r"\b(?:cp|mv|ln|rsync|install)\b[^\n;|&]*\s" + T + END,          # the last argument is the target
    r"\bsed\b[^\n;|&]*\s-i[^\n;|&]*" + T,
    r"(?<![\d&<>=-])>{1,2}\s*" + T,
    r"\btee\b[^\n;|&]*\s" + T,
    r"\bpatch\b[^\n;|&]*" + T,
    r"\bgit\s+-C\s+" + T + r"\s+(?:apply|checkout|stash|restore|reset|pull|am|cherry-pick)\b",
    r"\bcd\s+" + T + r"\s*(?:&&|;|\n)(?:(?!\bcd\b).)*?(?:\bgit\s+(?:apply|checkout|stash|restore|reset|pull|am|cherry-pick)\b|\bpatch\b|\bsed\b[^\n;|&]*\s-i|\bcp\b|\bmv\b|\brm\b)",
    r"\brm\b[^\n;|&]*\s" + T,
    r"\bopen\(\s*" + T + r"['\"]\s*,\s*['\"][wa]")]


def writes_installed(tool, args):
    if tool == "file_editor":
        return args.get("command") in ("create", "str_replace", "insert", "undo_edit") and str(args.get("path") or "").startswith("/testbed")
    return tool == "terminal" and any(p.search(str(args.get("command") or "")) for p in WRITES)


def outcome(output):
    """How a run of Django's tests ended."""
    if FAILED.search(output):
        return "failed"
    return "passed" if RAN.search(output) and OK.search(output) else "unreadable"
