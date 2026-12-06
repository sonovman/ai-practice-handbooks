import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import mcp_smoke  # noqa: E402

# 가짜 STDIO MCP 서버: initialize / tools/list / tools/call 에 답한다.
FAKE_SERVER = r'''
import json, sys
for line in sys.stdin:
    m = json.loads(line)
    if "id" not in m:
        continue
    if m["method"] == "initialize":
        r = {"protocolVersion": m["params"]["protocolVersion"], "capabilities": {"tools": {}},
             "serverInfo": {"name": "fake-markitdown", "version": "0"}}
    elif m["method"] == "tools/list":
        r = {"tools": [{"name": "convert_to_markdown", "inputSchema": {"type": "object"}}]}
    elif m["method"] == "tools/call":
        uri = m["params"]["arguments"]["uri"]
        r = {"content": [{"type": "text", "text": "# converted " + uri}], "isError": uri.endswith("bad.pdf")}
    else:
        print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "error": {"code": -32601, "message": "no"}}), flush=True)
        continue
    print("server log line (not json)", file=sys.stderr, flush=True)
    print(json.dumps({"jsonrpc": "2.0", "id": m["id"], "result": r}), flush=True)
'''


class T(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.srv = Path(self.tmp.name, "srv.py")
        self.srv.write_text(FAKE_SERVER, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def run_smoke(self, *pre):
        with redirect_stdout(io.StringIO()) as buf:
            code = mcp_smoke.run([*pre, "--timeout", "20", "--", sys.executable, str(self.srv)])
        return code, buf.getvalue()

    def test_list_tools(self):
        code, out = self.run_smoke()
        self.assertEqual(code, 0)
        self.assertIn("fake-markitdown", out)
        self.assertIn("convert_to_markdown", out)

    def test_call_with_file_uri_and_spaces(self):
        f = Path(self.tmp.name, "회의 자료.pdf")
        f.write_bytes(b"x")
        code, out = self.run_smoke("--file", str(f))
        self.assertEqual(code, 0)
        self.assertIn("file:", out)
        self.assertIn("%20", out)  # 띄어쓰기는 URI에서 %20

    def test_error_result_fails(self):
        f = Path(self.tmp.name, "bad.pdf")
        f.write_bytes(b"x")
        code, _ = self.run_smoke("--file", str(f))
        self.assertEqual(code, 1)

    def test_usage_and_missing_command(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(mcp_smoke.run(["--file", "x"]), 2)
            self.assertEqual(mcp_smoke.run(["--", "no-such-mcp-server-xyz"]), 1)


if __name__ == "__main__":
    unittest.main()
