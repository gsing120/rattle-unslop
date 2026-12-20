import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from rattle_unslop.cli import main as cli_main
from rattle_unslop.linter import ALL_RULE_CODES, lint_path, lint_text, rule_counts


class LinterTests(unittest.TestCase):
    def test_prose_tells(self):  # unslop-ignore
        findings = lint_text(
            "Let's delve into this seamless, cutting-edge platform — furthermore it will unlock your potential."
        )
        codes = {f.code for f in findings}
        self.assertTrue({"US001", "US006", "US007", "US011", "US004", "US009"} <= codes)

    def test_expanded_prose_tells_us016_to_us025(self):
        sample = (
            "In this evolving landscape, a rich tapestry of tools plays a crucial and pivotal role. "
            "Teams foster growth, showcase work, and underscore results in a vibrant hub "
            "nestled downtown that boasts low latency."
        )
        codes = {f.code for f in lint_text(sample, name="post.md")}
        expected = {
            "US016", "US017", "US018", "US019", "US020",
            "US021", "US022", "US023", "US024", "US025",
        }
        self.assertEqual(expected, codes)

    def test_landscape_orientation_is_not_flagged(self):
        findings = lint_text("Print the chart in landscape orientation on A4 paper.", name="guide.md")
        self.assertEqual(findings, [])

    def test_code_slop(self):
        findings = lint_text("try:\n    x()\nexcept Exception:\n    pass\n# TODO fix later\n", name="app.py")
        codes = {f.code for f in findings}
        self.assertIn("US101", codes)
        self.assertIn("US102", codes)

    def test_code_slop_ts_escapes_us109_to_us111(self):
        ts_code = (
            "// @ts-ignore\n"
            "// eslint-disable-next-line no-unused-vars\n"
            "function load(input: any): Promise<any> {\n"
            "  return (input as any);\n"
            "}\n"
        )
        codes = {f.code for f in lint_text(ts_code, name="client.ts")}
        self.assertTrue({"US109", "US110", "US111"} <= codes)

    def test_us109_ignores_comments_and_python_typing_any(self):
        py_code = (
            "from typing import Any\n"
            "# Accepts any key string.\n"
            "def serialize(payload: dict[str, Any]) -> dict[str, Any]:\n"
            "    return payload\n"
        )
        codes = {f.code for f in lint_text(py_code, name="model.py")}
        self.assertNotIn("US109", codes)

    def test_magic_numbers_us112(self):
        bad_py = "def retry(count):\n    if count > 7:\n        return count * 3500\n    return 0\n"
        codes = {f.code for f in lint_text(bad_py, name="retry.py")}
        self.assertIn("US112", codes)

        clean_py = (
            "MAX_RETRIES = 7\n"
            "BACKOFF_MS = 3500\n"
            "def retry(count):\n"
            "    if count > MAX_RETRIES:\n"
            "        return count * BACKOFF_MS\n"
            "    return 0\n"
        )
        self.assertEqual(lint_text(clean_py, name="retry.py"), [])

    def test_god_function_us113_python_and_ts(self):
        long_py = "def handle_all(x):\n" + "".join("    x = step(x)\n" for _ in range(65)) + "    return x\n"
        py_codes = {f.code for f in lint_text(long_py, name="worker.py")}
        self.assertIn("US113", py_codes)

        short_py = "def handle_one(x):\n    return step(x)\n"
        self.assertNotIn("US113", {f.code for f in lint_text(short_py, name="worker.py")})

        long_ts = "export function renderAll(x: number) {\n" + "".join("  x = next(x);\n" for _ in range(65)) + "  return x;\n}\n"
        ts_codes = {f.code for f in lint_text(long_ts, name="worker.ts")}
        self.assertIn("US113", ts_codes)

    def test_deep_nesting_us114_python_and_ts(self):
        deep_py = (
            "def run(items):\n"
            "    if items:\n"
            "        for item in items:\n"
            "            if item.ready:\n"
            "                while item.pending:\n"
            "                    item.step()\n"
        )
        self.assertIn("US114", {f.code for f in lint_text(deep_py, name="flow.py")})

        shallow_py = (
            "def run(items):\n"
            "    if not items:\n"
            "        return\n"
            "    for item in items:\n"
            "        if item.ready:\n"
            "            item.step()\n"
        )
        self.assertEqual(lint_text(shallow_py, name="flow.py"), [])

        deep_ts = (
            "function run(items: Item[]) {\n"
            "  if (items.length) {\n"
            "    for (const item of items) {\n"
            "      if (item.ready) {\n"
            "        while (item.pending) {\n"
            "          item.step();\n"
            "        }\n"
            "      }\n"
            "    }\n"
            "  }\n"
            "}\n"
        )
        self.assertIn("US114", {f.code for f in lint_text(deep_ts, name="flow.ts")})

        clean_jsx = (
            "export function CardList() {\n"
            "  return (\n"
            "    <main>\n"
            "      <section>\n"
            "        <article>\n"
            "          <div><p>Plain markup</p></div>\n"
            "        </article>\n"
            "      </section>\n"
            "    </main>\n"
            "  );\n"
            "}\n"
        )
        self.assertNotIn("US114", {f.code for f in lint_text(clean_jsx, name="CardList.jsx")})

    def test_design_rules_us301_to_us307_tsx_and_html(self):
        slop_tsx = (
            'import { Inter } from "next/font/google";\n'
            "export function Landing() {\n"
            "  return (\n"
            '    <section className="bg-gradient-to-r from-purple-600 to-blue-500 text-center">\n'
            '      <span className="inline-flex rounded-full px-3 py-1 text-xs uppercase">New</span>\n'
            '      <h1 className="text-5xl">Build faster</h1>\n'
            '      <img src="https://undraw.co/illustrations/hero.svg" alt="Hero" />\n'
            '      <div className="grid grid-cols-3 gap-6">\n'
            '        <div className="rounded-2xl shadow-xl p-6">One</div>\n'
            '        <div className="rounded-2xl shadow-xl p-6">Two</div>\n'
            '        <div className="rounded-2xl shadow-xl p-6">Three</div>\n'
            "      </div>\n"
            "    </section>\n"
            "  );\n"
            "}\n"
        )
        codes = {f.code for f in lint_text(slop_tsx, name="Landing.tsx")}
        expected = {"US301", "US302", "US303", "US304", "US305", "US306", "US307"}
        self.assertTrue(expected <= codes)

    def test_design_rules_css_and_html(self):
        slop_css = (
            "body { font-family: 'Inter', sans-serif; }\n"
            ".hero { text-align: center; background: linear-gradient(135deg, #6366f1, #3b82f6); }\n"
            ".eyebrow { border-radius: 9999px; font-size: 12px; }\n"
            ".features { display: grid; grid-template-columns: repeat(3, 1fr); }\n"
            ".card { box-shadow: 0 10px 15px rgba(0, 0, 0, 0.1); border-radius: 24px; }\n"
            ".panel { border-radius: 20px; }\n"
            ".modal { border-radius: 16px; }\n"
        )
        css_codes = {f.code for f in lint_text(slop_css, name="styles.css")}
        self.assertTrue({"US301", "US302", "US303", "US304", "US305", "US306"} <= css_codes)

        slop_html = (
            '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&display=swap" rel="stylesheet">\n'
            '<img src="/assets/undraw_analytics.svg" alt="Diagram">\n'
        )
        html_codes = {f.code for f in lint_text(slop_html, name="index.html")}
        self.assertTrue({"US303", "US307"} <= html_codes)

    def test_clean_design_and_paired_fonts(self):
        clean_css = (
            "body { font-family: 'Newsreader', Georgia, serif; background: #faf8f5; color: #1a1917; }\n"
            ".panel { border: 1px solid #d9d4cb; border-radius: 4px; }\n"
        )
        self.assertEqual(lint_text(clean_css, name="theme.css"), [])

        paired_html = (
            '<link href="https://fonts.googleapis.com/css2?family=Fraunces:wght@600&family=Inter:wght@400&display=swap" rel="stylesheet">\n'
            '<img src="/images/product-screenshot.png" alt="Terminal output">\n'
        )
        self.assertEqual(lint_text(paired_html, name="index.html"), [])

    def test_file_extension_scoping(self):
        # Code rules must not run on markdown; design rules must not run on python.
        md = "Use timeout 3500 ms and `// @ts-ignore` only in legacy migrations.\n"
        self.assertEqual(lint_text(md, name="notes.md"), [])

        py = 'GRADIENT = "from-purple-600 to-blue-500 shadow-xl"\n'
        self.assertEqual(lint_text(py, name="palette.py"), [])

    def test_clean_text_scores_high(self):
        self.assertEqual(lint_text("The parser rejects empty input. Tests cover it."), [])

    def test_fix_messages_name_root_cause(self):
        findings = lint_text("# workaround for now")
        self.assertTrue(any("Fix the real problem" in f.fix for f in findings))

    def test_rule_catalog_counts_and_uniqueness(self):
        codes = [code for code, _ in ALL_RULE_CODES]
        self.assertEqual(len(codes), len(set(codes)))
        self.assertEqual(len(codes), 51)
        self.assertEqual(
            rule_counts(),
            {"prose": 25, "code": 14, "ui": 5, "design": 7},
        )

    def test_determinism_and_cli_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "clean.md").write_text("The compiler checks every invariant.\n", encoding="utf-8")
            (root / "slop.html").write_text(
                '<div class="from-purple-600 to-blue-500 shadow-xl"></div>\n',
                encoding="utf-8",
            )
            first = lint_path(root).as_dict()
            second = lint_path(root).as_dict()
            self.assertEqual(first, second)

            buf = io.StringIO()
            with redirect_stdout(buf):
                code = cli_main([str(root), "--json", "--fail-under", "95"])
            self.assertEqual(code, 1)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["files_scanned"], 2)
            self.assertLess(payload["score"], 95)

            list_buf = io.StringIO()
            with redirect_stdout(list_buf):
                list_code = cli_main(["--list-rules", "--json"])
            self.assertEqual(list_code, 0)
            summary = json.loads(list_buf.getvalue())
            self.assertEqual(summary["total"], 51)


if __name__ == "__main__":
    unittest.main()
