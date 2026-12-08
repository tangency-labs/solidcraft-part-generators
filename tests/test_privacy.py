"""runtime.privacy patterns and tools/privacy on a temporary git repository. The forbidden strings are assembled from parts so that
this file itself passes tools/lint."""
import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import toolrepo
from toolrepo import git, run_tool, write

HOME = "/ho" + "me/"
MAC = "/Us" + "ers/"
BASEHOME = "/var/" + "home/"
RAY = "ra" + "y@"


def find(s, **kw):
    # re-import without a maintainer's private-words file so the result does not depend on the machine
    old = os.environ.get("SC_PARTS_PRIVATE_WORDS")
    os.environ["SC_PARTS_PRIVATE_WORDS"] = os.devnull
    try:
        import importlib
        from runtime import privacy
        importlib.reload(privacy)
        return privacy.find(s.encode() if isinstance(s, str) else s, **kw)
    finally:
        if old is None: os.environ.pop("SC_PARTS_PRIVATE_WORDS")
        else: os.environ["SC_PARTS_PRIVATE_WORDS"] = old


class Patterns(unittest.TestCase):
    def test_personal(self):
        for s in (HOME + "alice/x", "see " + MAC + "bob/Documents", "C:" + "\\Us" + "ers\\carol", "/ro" + "ot/.ssh", BASEHOME + "ray",
                  "mail " + RAY + "example.org", "a " + RAY):
            with self.subTest(s=s):
                self.assertEqual(find(s)[0], "personal path or address")

    def test_private_development_text(self):
        for s in ("claude.ai/" + "code/session_01", "CLAUDE.AI/" + "CODE/SESSION", "claude-" + "session: abc", "the Ora" + "cle said", "an ORA" + "CLE"):
            with self.subTest(s=s):
                self.assertEqual(find(s)[0], "private development text")

    def test_clean_text(self):
        for s in ("tools/lint and runtime/privacy.py", "orac" + "les are fine, orac" + "lefree", "ray", "ray at home",
                  "/usr/share/doc", "ordinary catalogue text, aluminium"):
            with self.subTest(s=s):
                self.assertIsNone(find(s))

    def test_returns_the_matched_text(self):
        self.assertEqual(find("x " + HOME + "alice/y"), ("personal path or address", HOME + "alice"))

    def test_text_false_checks_only_personal(self):
        self.assertIsNone(find("ora" + "cle", text=False))
        self.assertIsNotNone(find(HOME + "a", text=False))

    def test_bytes_input_with_invalid_utf8(self):
        self.assertEqual(find(b"\xff\xfe " + HOME.encode() + b"a")[0], "personal path or address")

    def test_local_words_file(self):
        with tempfile.TemporaryDirectory() as t:
            f = Path(t) / "words"
            f.write_text("# comment\n\nsecretbox\nfoo\\d+\n")
            old = os.environ.get("SC_PARTS_PRIVATE_WORDS")
            os.environ["SC_PARTS_PRIVATE_WORDS"] = str(f)
            try:
                import importlib
                from runtime import privacy
                importlib.reload(privacy)
                self.assertEqual(privacy.find(b"my SecretBox"), ("private word", "SecretBox"))
                self.assertEqual(privacy.find(b"x foo42")[1], "foo42")
                self.assertIsNone(privacy.find(b"comment"))
                self.assertIsNone(privacy.find(b"secretbox", text=False))
            finally:
                if old is None: os.environ.pop("SC_PARTS_PRIVATE_WORDS")
                else: os.environ["SC_PARTS_PRIVATE_WORDS"] = old
                importlib.reload(privacy)


class Tool(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        git(self.root, "init", "-q", "-b", "main")
        toolrepo.copy_tools(self.root, ["privacy"], runtime=True)
        write(self.root, "a.txt", "x\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "base")
        self.base = git(self.root, "rev-parse", "HEAD").stdout.strip()

    def commit(self, msg, **env):
        write(self.root, "f.txt", msg)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", msg, **env)

    def run_(self):
        return run_tool(self.root, "privacy", f"{self.base}..HEAD")

    def test_clean_commit(self):
        self.commit("tools: a fix")
        r = self.run_()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("1 commit(s) clean", r.stdout)

    def test_no_commits(self):
        self.assertIn("0 commit(s) clean", self.run_().stdout)

    def test_message_with_personal_path(self):
        self.commit("tools: fix, run in " + HOME + "alice/work")
        r = self.run_()
        self.assertEqual(r.returncode, 1)
        self.assertIn("personal path or address", r.stdout)

    def test_message_with_session_link(self):
        self.commit("tools: x\n\nhttps://claude.ai/" + "code/session_01abc")
        r = self.run_()
        self.assertEqual(r.returncode, 1)
        self.assertIn("private development text", r.stdout)

    def test_non_noreply_author_address(self):
        self.commit("tools: x", GIT_AUTHOR_EMAIL="someone@example.org")
        r = self.run_()
        self.assertEqual(r.returncode, 1)
        self.assertIn("not a GitHub noreply address", r.stdout)

    def test_non_noreply_committer_address(self):
        self.commit("tools: x", GIT_COMMITTER_EMAIL="someone@example.org")
        self.assertEqual(self.run_().returncode, 1)

    def test_noreply_forms_and_empty_address_are_fine(self):
        self.commit("tools: a", GIT_AUTHOR_EMAIL="12345+u@users.noreply.github.com")
        self.commit("tools: b", GIT_COMMITTER_EMAIL="noreply@github.com")
        self.commit("tools: c", GIT_AUTHOR_EMAIL="", GIT_COMMITTER_EMAIL="")
        r = self.run_()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("3 commit(s) clean", r.stdout)

    def test_counts_each_bad_commit(self):
        self.commit("tools: a " + HOME + "x")
        self.commit("tools: b " + MAC + "y")
        self.commit("tools: fine")
        r = self.run_()
        self.assertIn("3 commit(s) checked, 2 problem(s)", r.stdout)


if __name__ == "__main__":
    unittest.main()
