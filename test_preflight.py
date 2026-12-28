import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from preflight import inspect_macro, main


class Tests(unittest.TestCase):
    def test_drag(self):
        report = inspect_macro([[0, "d", 1, 2, "left"], [1, "m", 2, 3],
                                [2, "u", 2, 3, "left"], [3, "s", 2, 3, 0, -1]])
        self.assertEqual((report["pointer_events"], report["held_at_end"]), (4, 0))

    def test_unbalanced(self):
        report = inspect_macro([[0, "u", 1, 2, "left"], [1, "kd", {"vk": 42}]])
        self.assertEqual((report["unmatched_releases"], report["held_at_end"]), (1, 1))

    def test_invalid(self):
        for data in ([], {}, [[True, "m", 1, 2]], [[0, "kd", {}]],
                     [[0, "m", 1, 2], [-1, "m", 0, 0]], [[0, "unknown"]],
                     [[0, "s", 0, 1, 2, float("nan")]]):
            with self.assertRaises(ValueError):
                inspect_macro(data)

    def test_private_output_and_exit_codes(self):
        key = {"n": "PRIVATE_MARKER"}
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "PRIVATE_MARKER.ttp"
            for content, code in [([[0, "m", 1, 2]], 0), ({"events": [
                    [0, "kd", key], [1, "kd", key], [2, "ku", key]],
                    "window": "PRIVATE_MARKER"}, 1), ("PRIVATE_MARKER", 2)]:
                raw = json.dumps(content)
                path.write_text(raw)
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                    self.assertEqual(main([str(path), "--json"]), code)
                self.assertNotIn("PRIVATE_MARKER", out.getvalue())
                self.assertEqual(path.read_text(), raw)
                if code == 1:
                    self.assertEqual(json.loads(out.getvalue())["held_at_end"], 0)
