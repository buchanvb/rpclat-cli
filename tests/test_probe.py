import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from probe import RpcError, parse_block, parse_endpoints, sample


def ok_transport(result):
    def transport(url, payload, timeout):
        return {"jsonrpc": "2.0", "id": payload["id"], "result": result}

    return transport


class ParseEndpointsTest(unittest.TestCase):
    def test_label_and_url(self):
        rows = parse_endpoints("alpha https://rpc.alpha.internal\n")
        self.assertEqual(rows, [("alpha", "https://rpc.alpha.internal")])

    def test_bare_url_becomes_its_own_label(self):
        rows = parse_endpoints("https://rpc.beta.internal\n")
        self.assertEqual(rows[0][0], "https://rpc.beta.internal")

    def test_comments_and_blank_lines_skipped(self):
        text = "# shortlist\n\n   \nbeta https://rpc.beta.internal\n"
        self.assertEqual(len(parse_endpoints(text)), 1)

    def test_empty_list_rejected(self):
        with self.assertRaises(ValueError):
            parse_endpoints("\n# nothing here\n")

    def test_non_http_scheme_rejected(self):
        with self.assertRaises(ValueError):
            parse_endpoints("ws wss://rpc.gamma.internal")


class QuantityTest(unittest.TestCase):
    def test_hex_quantity(self):
        self.assertEqual(parse_block("0x1f"), 31)

    def test_integer_passthrough(self):
        self.assertEqual(parse_block(12), 12)

    def test_malformed_quantity_rejected(self):
        with self.assertRaises(RpcError):
            parse_block("not-a-block")


class SampleTest(unittest.TestCase):
    def test_all_samples_collected(self):
        row = sample(
            ("alpha", "https://rpc.alpha.internal"),
            samples=3,
            transport=ok_transport("0x10"),
        )
        self.assertEqual(row["samples"], 3)
        self.assertEqual(row["head"], 16)
        self.assertIsNotNone(row["median_ms"])

    def test_error_payload_is_counted(self):
        def failing(url, payload, timeout):
            return {"error": {"message": "rate limited"}}

        row = sample(("alpha", "https://rpc.alpha.internal"), samples=2, transport=failing)
        self.assertEqual(row["samples"], 0)
        self.assertEqual(len(row["errors"]), 2)
