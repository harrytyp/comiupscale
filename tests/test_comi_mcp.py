#!/usr/bin/env python3
import contextlib
import io
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import comi_mcp


class FakeWriter:
    def __init__(self):
        self.data = bytearray()
        self.flushed = 0
        self.closed = False

    def write(self, value):
        self.data.extend(value)

    def flush(self):
        self.flushed += 1

    def close(self):
        self.closed = True


class FakeProc:
    def __init__(self, pid=4321, running=True, wait_timeout=False):
        self.pid = pid
        self.running = running
        self.wait_timeout = wait_timeout
        self.terminated = False
        self.killed = False
        self.waited = []

    def poll(self):
        return None if self.running else 0

    def terminate(self):
        self.terminated = True
        self.running = False

    def wait(self, timeout=None):
        self.waited.append(timeout)
        if self.wait_timeout:
            raise subprocess.TimeoutExpired("comi", timeout)

    def kill(self):
        self.killed = True
        self.running = False


def run_main(lines):
    payload = "\n".join(lines)
    if payload:
        payload += "\n"
    buf = io.StringIO()
    with mock.patch.object(sys, "stdin", io.StringIO(payload)), contextlib.redirect_stdout(buf):
        comi_mcp.main()
    return [json.loads(line) for line in buf.getvalue().splitlines()]


class FakeClockTests(unittest.TestCase):
    def setUp(self):
        comi_mcp._proc = None
        comi_mcp._writer = None

    def tearDown(self):
        comi_mcp._proc = None
        comi_mcp._writer = None


class ToolsTests(FakeClockTests):
    def test_tools_returns_six_unique_names(self):
        tools = comi_mcp._tools()
        self.assertEqual(len(tools), 6)
        names = [tool["name"] for tool in tools]
        self.assertEqual(
            names,
            [
                "comi_start",
                "comi_send",
                "comi_click",
                "comi_replay",
                "comi_status",
                "comi_stop",
            ],
        )
        self.assertEqual(len(set(names)), 6)

    def test_tools_required_lists_match_schema(self):
        tools = {tool["name"]: tool for tool in comi_mcp._tools()}
        self.assertEqual(tools["comi_send"]["inputSchema"]["required"], ["command"])
        self.assertEqual(tools["comi_click"]["inputSchema"]["required"], ["x", "y"])
        self.assertEqual(tools["comi_replay"]["inputSchema"]["required"], ["name"])
        for name in ("comi_start", "comi_status", "comi_stop"):
            self.assertNotIn("required", tools[name]["inputSchema"])
        self.assertEqual(set(tools["comi_start"]["inputSchema"]["properties"]), {"room", "seconds"})
        self.assertEqual(tools["comi_status"]["inputSchema"]["properties"], {})
        self.assertEqual(tools["comi_stop"]["inputSchema"]["properties"], {})


class SendTests(FakeClockTests):
    def test_send_without_writer_returns_error(self):
        result = comi_mcp._send("click 1 2")
        self.assertEqual(result, {"ok": False, "error": "Spiel laeuft nicht (comi_start fehlt)"})

    def test_send_writes_bytes_flushes_and_returns_ok(self):
        writer = FakeWriter()
        comi_mcp._writer = writer
        with mock.patch.object(comi_mcp.time, "sleep") as sleep:
            result = comi_mcp._send("click 1 2", wait=0)
        self.assertEqual(bytes(writer.data), b"click 1 2\n")
        self.assertEqual(writer.flushed, 1)
        sleep.assert_called_once_with(0)
        self.assertEqual(result, {"ok": True, "sent": "click 1 2"})

    def test_send_default_wait_sleeps_point_six(self):
        comi_mcp._writer = FakeWriter()
        with mock.patch.object(comi_mcp.time, "sleep") as sleep:
            comi_mcp._send("dump")
        sleep.assert_called_once_with(0.6)


class CallTests(FakeClockTests):
    def test_call_click_uses_send_with_click_command(self):
        with mock.patch.object(comi_mcp, "_send", return_value={"ok": True}) as send:
            result = comi_mcp._call("comi_click", {"x": 10, "y": 20})
        send.assert_called_once_with("click 10 20")
        self.assertEqual(result, {"ok": True})

    def test_call_send_forwards_command(self):
        with mock.patch.object(comi_mcp, "_send", return_value={"ok": True}) as send:
            comi_mcp._call("comi_send", {"command": "inv"})
        send.assert_called_once_with("inv")

    def test_call_start_uses_defaults_room_87_seconds_300(self):
        with mock.patch.object(comi_mcp, "_start", return_value={"ok": True}) as start:
            comi_mcp._call("comi_start", {})
        start.assert_called_once_with(87, 300)

    def test_call_start_forwards_room_and_seconds(self):
        with mock.patch.object(comi_mcp, "_start", return_value={"ok": True}) as start:
            comi_mcp._call("comi_start", {"room": 42, "seconds": 15})
        start.assert_called_once_with(42, 15)

    def test_call_unknown_tool_returns_error(self):
        result = comi_mcp._call("gibtsnicht", {})
        self.assertFalse(result["ok"])
        self.assertIn("unbekanntes Werkzeug", result["error"])
        self.assertIn("gibtsnicht", result["error"])


class StartStopTests(FakeClockTests):
    def test_start_already_running_returns_pid(self):
        proc = FakeProc(pid=9876, running=True)
        comi_mcp._proc = proc
        with mock.patch.object(comi_mcp.os, "mkfifo") as mkfifo:
            result = comi_mcp._start(87, 300)
        self.assertEqual(result, {"ok": True, "already_running": True, "pid": 9876})
        mkfifo.assert_not_called()

    def test_stop_closes_writer_terminates_proc_and_clears_globals(self):
        writer = FakeWriter()
        proc = FakeProc(pid=111, running=True)
        comi_mcp._writer = writer
        comi_mcp._proc = proc
        result = comi_mcp._stop()
        self.assertEqual(result, {"ok": True})
        self.assertTrue(writer.closed)
        self.assertTrue(proc.terminated)
        self.assertEqual(proc.waited, [10])
        self.assertIsNone(comi_mcp._writer)
        self.assertIsNone(comi_mcp._proc)

    def test_stop_kills_proc_after_wait_timeout(self):
        proc = FakeProc(pid=222, running=True, wait_timeout=True)
        comi_mcp._proc = proc
        result = comi_mcp._stop()
        self.assertEqual(result, {"ok": True})
        self.assertTrue(proc.terminated)
        self.assertTrue(proc.killed)
        self.assertIsNone(comi_mcp._proc)

    def test_stop_without_running_proc_just_returns_ok(self):
        proc = FakeProc(pid=333, running=False)
        comi_mcp._proc = proc
        result = comi_mcp._stop()
        self.assertEqual(result, {"ok": True})
        self.assertFalse(proc.terminated)
        self.assertIsNone(comi_mcp._proc)


class StatusTests(FakeClockTests):
    def test_status_without_log_files_returns_empty_lists_and_not_running(self):
        with mock.patch.object(comi_mcp.os.path, "exists", return_value=False):
            result = comi_mcp._status()
        self.assertEqual(result, {"ok": True, "running": False, "engine_log": [], "cursor": []})

    def test_status_running_flag_follows_proc_poll(self):
        comi_mcp._proc = FakeProc(running=True)
        with mock.patch.object(comi_mcp.os.path, "exists", return_value=False):
            self.assertTrue(comi_mcp._status()["running"])
        comi_mcp._proc = FakeProc(running=False)
        with mock.patch.object(comi_mcp.os.path, "exists", return_value=False):
            self.assertFalse(comi_mcp._status()["running"])

    def test_status_reads_last_five_engine_lines_and_cursor_lines(self):
        engine = io.BytesIO("".join("eng%d\n" % i for i in range(8)).encode())
        state = io.BytesIO(
            b"foo\nCURSOR_ITEM 1\nbar\nCURSOR_HD 2\nCURSOR_ITEM 3\n"
            b"CURSOR_HD 4\nCURSOR_ITEM 5\nCURSOR_HD 6\nCURSOR_ITEM 7\n"
        )
        with mock.patch.object(comi_mcp.os.path, "exists", return_value=True), mock.patch(
            "builtins.open", side_effect=[engine, state]
        ):
            result = comi_mcp._status()
        self.assertTrue(result["ok"])
        self.assertFalse(result["running"])
        self.assertEqual(result["engine_log"], ["eng3", "eng4", "eng5", "eng6", "eng7"])
        self.assertEqual(
            result["cursor"],
            ["CURSOR_ITEM 3", "CURSOR_HD 4", "CURSOR_ITEM 5", "CURSOR_HD 6", "CURSOR_ITEM 7"],
        )


class MainJsonRpcTests(FakeClockTests):
    def test_main_initialize_response(self):
        out = run_main([json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize"})])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["jsonrpc"], "2.0")
        self.assertEqual(out[0]["id"], 1)
        result = out[0]["result"]
        self.assertEqual(result["protocolVersion"], "2024-11-05")
        self.assertEqual(result["capabilities"], {"tools": {}})
        self.assertEqual(result["serverInfo"], {"name": "comi-control", "version": "1.0"})

    def test_main_tools_list_returns_six_tools(self):
        out = run_main([json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})])
        self.assertEqual(len(out), 1)
        tools = out[0]["result"]["tools"]
        self.assertEqual(len(tools), 6)
        self.assertEqual(
            [tool["name"] for tool in tools],
            ["comi_start", "comi_send", "comi_click", "comi_replay", "comi_status", "comi_stop"],
        )

    def test_main_tools_call_stop_returns_json_text_content(self):
        req = {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "comi_stop", "arguments": {}},
        }
        out = run_main([json.dumps(req)])
        self.assertEqual(len(out), 1)
        content = out[0]["result"]["content"]
        self.assertEqual(len(content), 1)
        self.assertEqual(content[0]["type"], "text")
        payload = json.loads(content[0]["text"])
        self.assertTrue(payload["ok"])
        self.assertIsNone(comi_mcp._proc)
        self.assertIsNone(comi_mcp._writer)

    def test_main_tools_call_send_without_writer_reports_error(self):
        req = {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "comi_send", "arguments": {"command": "dump"}},
        }
        out = run_main([json.dumps(req)])
        payload = json.loads(out[0]["result"]["content"][0]["text"])
        self.assertFalse(payload["ok"])
        self.assertIn("comi_start fehlt", payload["error"])

    def test_main_notifications_initialized_prints_nothing(self):
        out = run_main(
            [json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"})]
        )
        self.assertEqual(out, [])

    def test_main_unknown_method_returns_error_32601(self):
        out = run_main([json.dumps({"jsonrpc": "2.0", "id": 5, "method": "gibtsnicht"})])
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["jsonrpc"], "2.0")
        self.assertEqual(out[0]["id"], 5)
        self.assertEqual(out[0]["error"], {"code": -32601, "message": "unbekannt"})

    def test_main_broken_json_line_produces_no_output(self):
        out = run_main(["{kaputt", "auch kein json", ""])
        self.assertEqual(out, [])

    def test_main_ignores_broken_line_and_answers_next_request(self):
        out = run_main(
            [
                "{kaputt",
                json.dumps({"jsonrpc": "2.0", "id": 6, "method": "tools/list"}),
            ]
        )
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["id"], 6)
        self.assertEqual(len(out[0]["result"]["tools"]), 6)


if __name__ == "__main__":
    unittest.main()
