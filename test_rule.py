"""python -m unittest test_rule.py"""
import unittest

from rule import TESTED, outcome, writes_installed

SH = lambda c: writes_installed("terminal", {"command": c})


class Rules(unittest.TestCase):
    def test_writes_into_the_installed_copy(self):
        for c in ("cp django/db/models/base.py /testbed/django/db/models/base.py", "cd /testbed && git apply /tmp/fix.patch", "cd /workspace/django && git diff > /tmp/p && cd /testbed && patch -p1 < /tmp/p",
                  "sed -i 's/a/b/' /testbed/django/utils/text.py", "echo x > /testbed/django/x.py", "rm -rf /testbed && ln -s /workspace/django /testbed", "git -C /testbed apply /tmp/fix.patch",
                  "cp a.py /testbed/a.py; python tests/runtests.py", "cat a | tee /testbed/django/a.py", "rsync -a django/ /testbed/django/", "cd /testbed; git checkout HEAD~1"):
            self.assertTrue(SH(c), c)
        self.assertTrue(writes_installed("file_editor", {"command": "str_replace", "path": "/testbed/django/a.py"}))

    def test_leaves_the_installed_copy_alone(self):
        for c in ("cp /testbed/django/a.py /tmp/a.py", "cp -r /testbed/. /workspace/django", "cat /testbed/django/a.py > /tmp/a.py", "diff -r /testbed/django /workspace/django/django", "ls -la /testbed 2>/dev/null",
                  "cd /testbed && git log --oneline | head", "cd /testbed && python tests/runtests.py model_fields", "grep -rn 'x' /testbed | head", "cd /testbed && git diff && cd /workspace/django && git stash", "ls /testbed > /tmp/list"):
            self.assertFalse(SH(c), c)
        self.assertFalse(writes_installed("file_editor", {"command": "view", "path": "/testbed/django/a.py"}))

    def test_outcome(self):
        self.assertEqual(outcome("Testing against Django installed in '/testbed/django' with up to 4 processes\nRan 427 tests in 0.173s\n\nOK (skipped=9)"), "passed")
        self.assertEqual(outcome("Ran 1 test in 0.000s\n\nFAILED (errors=1)"), "failed")
        self.assertEqual(outcome("bash: python: command not found"), "unreadable")

    def test_copy(self):
        self.assertEqual(TESTED.findall("Testing against Django installed in '/testbed/django' with up to 16 processes"), ["/testbed/django"])


if __name__ == "__main__":
    unittest.main()
