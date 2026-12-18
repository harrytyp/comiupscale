#!/usr/bin/env python3
import base64
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock
import urllib.error

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import vision_qa


CATEGORIES = ("backgrounds", "costumes", "objects", "fonts", "overall")


def valid_analysis():
    return {
        "backgrounds": {"score": 8, "description": "sharp"},
        "costumes": {"score": 6, "description": "ok"},
        "objects": {"score": 7, "description": "clean"},
        "fonts": {"score": 9, "description": "crisp"},
        "overall": {"score": 7, "description": "good"},
    }


class FakeResponse:
    def __init__(self, body):
        self._body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return self._body


class ApiConfigTests(unittest.TestCase):
    def test_default_base_with_primary_key(self):
        env = {"OPENCODE_GO_API_KEY": "primary-key"}
        with mock.patch.dict(os.environ, env, clear=True):
            key, base = vision_qa.get_api_config()
        self.assertEqual(key, "primary-key")
        self.assertEqual(base, vision_qa.DEFAULT_API_BASE)

    def test_fallback_to_openai_key(self):
        env = {"OPENAI_API_KEY": "openai-key"}
        with mock.patch.dict(os.environ, env, clear=True):
            key, base = vision_qa.get_api_config()
        self.assertEqual(key, "openai-key")
        self.assertEqual(base, vision_qa.DEFAULT_API_BASE)

    def test_no_keys_returns_empty_key(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            key, base = vision_qa.get_api_config()
        self.assertEqual(key, "")
        self.assertEqual(base, vision_qa.DEFAULT_API_BASE)

    def test_custom_base_url_preserved_verbatim(self):
        env = {
            "OPENCODE_GO_API_KEY": "primary-key",
            "OPENCODE_GO_BASE_URL": "http://x/",
        }
        with mock.patch.dict(os.environ, env, clear=True):
            key, base = vision_qa.get_api_config()
        self.assertEqual(key, "primary-key")
        self.assertEqual(base, "http://x/")

    def test_primary_key_precedes_fallback_key(self):
        env = {
            "OPENCODE_GO_API_KEY": "primary-key",
            "OPENAI_API_KEY": "openai-key",
        }
        with mock.patch.dict(os.environ, env, clear=True):
            key, _ = vision_qa.get_api_config()
        self.assertEqual(key, "primary-key")

    def test_constants(self):
        self.assertEqual(vision_qa.DEFAULT_API_BASE, "https://opencode.ai/zen/go/v1")
        self.assertEqual(vision_qa.DEFAULT_MODEL, "mimo-v2.5")
        self.assertEqual(vision_qa.REQUEST_TIMEOUT, 120)


class HelperTests(unittest.TestCase):
    def test_mime_types(self):
        expected = {
            "a.png": "image/png",
            "a.PNG": "image/png",
            "a.jpg": "image/jpeg",
            "a.jpeg": "image/jpeg",
            "a.bmp": "image/bmp",
            "a.gif": "image/gif",
            "a.webp": "image/webp",
            "a.tiff": "image/png",
            "noext": "image/png",
        }
        for name, mime in expected.items():
            with self.subTest(name=name):
                self.assertEqual(vision_qa.get_mime_type(name), mime)

    def test_image_to_base64(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "three.bin"
            path.write_bytes(b"abc")
            self.assertEqual(vision_qa.image_to_base64(str(path)), "YWJj")
            self.assertEqual(base64.b64decode(vision_qa.image_to_base64(str(path))), b"abc")


class ParseVisionResponseTests(unittest.TestCase):
    def test_plain_json_preserved_with_metadata(self):
        raw = json.dumps(valid_analysis())
        result = vision_qa.parse_vision_response(raw, "test-model")
        for cat in CATEGORIES:
            self.assertEqual(result[cat]["score"], valid_analysis()[cat]["score"])
            self.assertEqual(result[cat]["description"], valid_analysis()[cat]["description"])
        self.assertEqual(result["raw_response"], raw)
        self.assertEqual(result["model"], "test-model")
        self.assertNotIn("parse_error", result)

    def test_code_fence_is_stripped(self):
        raw = "```json\n" + json.dumps(valid_analysis()) + "\n```"
        result = vision_qa.parse_vision_response(raw, "test-model")
        self.assertEqual(result["backgrounds"]["score"], 8)
        self.assertEqual(result["raw_response"], raw)

    def test_json_with_surrounding_text_found_by_regex(self):
        raw = "Here is my analysis:\n" + json.dumps(valid_analysis()) + "\nThanks!"
        result = vision_qa.parse_vision_response(raw, "test-model")
        self.assertEqual(result["overall"]["score"], 7)
        self.assertEqual(result["raw_response"], raw)

    def test_unparseable_text_returns_parse_error(self):
        raw = "definitely not json"
        result = vision_qa.parse_vision_response(raw, "test-model")
        self.assertTrue(result["parse_error"])
        for cat in CATEGORIES:
            self.assertEqual(result[cat]["score"], 0)
        self.assertEqual(result["raw_response"], raw)
        self.assertEqual(result["model"], "test-model")

    def test_missing_category_is_added(self):
        analysis = valid_analysis()
        del analysis["fonts"]
        raw = json.dumps(analysis)
        result = vision_qa.parse_vision_response(raw, "test-model")
        self.assertEqual(
            result["fonts"],
            {"score": 0, "description": "Missing category: fonts"},
        )
        self.assertEqual(result["raw_response"], raw)

    def test_category_without_score_gets_zero(self):
        analysis = valid_analysis()
        del analysis["objects"]["score"]
        raw = json.dumps(analysis)
        result = vision_qa.parse_vision_response(raw, "test-model")
        self.assertEqual(result["objects"]["score"], 0)
        self.assertEqual(result["objects"]["description"], "clean")

    def test_category_without_description_gets_empty_string(self):
        analysis = valid_analysis()
        del analysis["costumes"]["description"]
        raw = json.dumps(analysis)
        result = vision_qa.parse_vision_response(raw, "test-model")
        self.assertEqual(result["costumes"]["score"], 6)
        self.assertEqual(result["costumes"]["description"], "")

    def test_raw_response_is_original_text(self):
        raw = "  " + json.dumps(valid_analysis()) + "  "
        result = vision_qa.parse_vision_response(raw, "test-model")
        self.assertEqual(result["raw_response"], raw)


class CallVisionApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.image = Path(self.tmp.name) / "shot.png"
        self.image.write_bytes(b"abc")

    def _api_content(self):
        return json.dumps(valid_analysis())

    def test_successful_call_without_network(self):
        body = json.dumps({
            "choices": [{"message": {"content": self._api_content()}}]
        }).encode("utf-8")
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(body)) as m:
            result = vision_qa.call_vision_api(
                str(self.image), "secret", "http://api.test/", "test-model"
            )
        self.assertEqual(result["model"], "test-model")
        self.assertEqual(result["raw_response"], self._api_content())
        self.assertEqual(result["backgrounds"]["score"], 8)
        self.assertEqual(m.call_count, 1)

    def test_request_url_headers_timeout(self):
        body = json.dumps({
            "choices": [{"message": {"content": self._api_content()}}]
        }).encode("utf-8")
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(body)) as m:
            vision_qa.call_vision_api(
                str(self.image), "secret", "http://api.test/v1/", "test-model"
            )
        req = m.call_args[0][0]
        kwargs = m.call_args[1]
        self.assertEqual(req.full_url, "http://api.test/v1/chat/completions")
        self.assertEqual(req.get_header("Authorization"), "Bearer secret")
        self.assertEqual(kwargs["timeout"], 120)
        self.assertEqual(kwargs["timeout"], vision_qa.REQUEST_TIMEOUT)

    def test_http_error_returns_http_status(self):
        err = urllib.error.HTTPError(
            "http://api.test/v1/chat/completions", 500, "x", {}, io.BytesIO(b"boom")
        )
        with mock.patch("urllib.request.urlopen", side_effect=err):
            result = vision_qa.call_vision_api(
                str(self.image), "secret", "http://api.test", "test-model"
            )
        self.assertIn("HTTP 500", result["error"])
        self.assertEqual(result["model"], "test-model")

    def test_urlopen_exception_returns_request_failed(self):
        with mock.patch("urllib.request.urlopen", side_effect=OSError("connection down")):
            result = vision_qa.call_vision_api(
                str(self.image), "secret", "http://api.test", "test-model"
            )
        self.assertIn("Request failed", result["error"])
        self.assertEqual(result["model"], "test-model")

    def test_error_object_in_urlopen_returns_request_failed(self):
        with mock.patch(
            "urllib.request.urlopen",
            side_effect=Exception('{"error": "upstream failure"}'),
        ):
            result = vision_qa.call_vision_api(
                str(self.image), "secret", "http://api.test", "test-model"
            )
        self.assertIn("Request failed", result["error"])
        self.assertEqual(result["model"], "test-model")

    def test_json_without_choices_returns_unexpected_structure(self):
        body = json.dumps({"error": "bad things"}).encode("utf-8")
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(body)):
            result = vision_qa.call_vision_api(
                str(self.image), "secret", "http://api.test", "test-model"
            )
        self.assertIn("Unexpected response structure", result["error"])
        self.assertEqual(result["model"], "test-model")

    def test_invalid_json_response_returns_error(self):
        body = b"not-json"
        with mock.patch("urllib.request.urlopen", return_value=FakeResponse(body)):
            result = vision_qa.call_vision_api(
                str(self.image), "secret", "http://api.test", "test-model"
            )
        self.assertIn("Invalid JSON response", result["error"])
        self.assertEqual(result["model"], "test-model")


class MainTests(unittest.TestCase):
    def test_missing_file_exits_with_error_json(self):
        argv = ["vision_qa.py", "/nonexistent/does-not-exist.png"]
        out = io.StringIO()
        with mock.patch.object(sys, "argv", argv), redirect_stdout(out):
            with self.assertRaises(SystemExit) as cm:
                vision_qa.main()
        self.assertEqual(cm.exception.code, 1)
        payload = json.loads(out.getvalue())
        self.assertIn("File not found", payload["error"])

    def test_no_api_key_exits_without_network_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            img = Path(tmp) / "shot.png"
            img.write_bytes(b"abc")
            argv = ["vision_qa.py", str(img)]
            out = io.StringIO()
            with mock.patch.dict(os.environ, {}, clear=True), \
                    mock.patch.object(sys, "argv", argv), \
                    mock.patch("urllib.request.urlopen") as m, \
                    redirect_stdout(out):
                with self.assertRaises(SystemExit) as cm:
                    vision_qa.main()
            self.assertEqual(cm.exception.code, 1)
            payload = json.loads(out.getvalue())
            self.assertIn("No API key found", payload["error"])
            self.assertEqual(m.call_count, 0)


if __name__ == "__main__":
    unittest.main()
