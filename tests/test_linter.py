import unittest

from rattle_unslop.linter import lint_text


class LinterTests(unittest.TestCase):
    def test_prose_tells(self):  # unslop-ignore
        findings = lint_text("Let's delve into this seamless, cutting-edge platform — furthermore it will unlock your potential.")
        codes = {f.code for f in findings}
        self.assertTrue({"US001", "US006", "US007", "US011", "US004", "US009"} <= codes)

    def test_code_slop(self):
        findings = lint_text("try:\n    x()\nexcept Exception:\n    pass\n# TODO fix later\n")
        codes = {f.code for f in findings}
        self.assertIn("US101", codes)
        self.assertIn("US102", codes)

    def test_clean_text_scores_high(self):
        self.assertEqual(lint_text("The parser rejects empty input. Tests cover it."), [])

    def test_fix_messages_name_root_cause(self):
        findings = lint_text("# workaround for now")
        self.assertTrue(any("Fix the real problem" in f.fix for f in findings))


if __name__ == "__main__":
    unittest.main()
