import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import rpclat


def fixed_transport(url, payload, timeout):
    return {"jsonrpc": "2.0", "id": payload["id"], "result": "0x2a"}


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.list_file = self.dir / "endpoints.txt"
        self.list_file.write_text(
            "alpha https://rpc.alpha.internal\nbeta https://rpc.beta.internal\n",
            encoding="utf-8",
        )

    def run_cli(self, *extra):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = rpclat.main([str(self.list_file), *extra], transport=fixed_transport)
        return code, buffer.getvalue()

    def test_table_output_lists_endpoints(self):
        code, out = self.run_cli("--samples", "2")
        self.assertEqual(code, 0)
        self.assertIn("endpoint", out)
        self.assertIn("alpha", out)

    def test_json_output_is_parseable(self):
        code, out = self.run_cli("--json", "--samples", "1")
        payload = json.loads(out)
        self.assertEqual(code, 0)
        self.assertEqual(len(payload["endpoints"]), 2)

    def test_sqlite_file_written(self):
        database = self.dir / "runs.sqlite"
        self.run_cli("--db", str(database), "--samples", "1")
        self.assertTrue(database.exists())

    def test_zero_samples_rejected(self):
        with self.assertRaises(SystemExit):
            self.run_cli("--samples", "0")
