#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""github_readonly_check 的单元测试（全部 mock 网络，不发起真实请求）。"""

import io
import json
import os
import sys
import unittest
import urllib.error
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import github_readonly_check as g  # noqa: E402


def fake_http_get(url, token=None):
    """根据 URL 返回合法的 GitHub API 结构。"""
    if url.endswith("/user"):
        return 200, {"X-OAuth-Scopes": "repo"}, {"login": "octocat"}
    if "/search/repositories" in url:
        return 200, {}, {"total_count": 1}
    if "/contents/" in url:
        return 200, {}, {
            "type": "file",
            "name": "README",
            "sha": "980a0d5f19a64b4b30a87d4206aade58726b60e3",
            "content": "SGVsbG8gV29ybGQh",
        }
    if "/branches" in url:
        return 200, {}, [{"name": "master"}, {"name": "dev"}]
    if "/commits" in url:
        return 200, {}, [{"sha": "7fd1a60b01f91b314f59955a4e4d4e80d8edf11d"}]
    if "/pulls" in url:
        return 200, {}, [{"number": 1, "title": "demo"}]
    if "/repos/" in url:
        return 200, {}, {
            "full_name": "octocat/Hello-World",
            "private": False,
            "default_branch": "master",
        }
    raise AssertionError("unexpected url: %s" % url)


class FakeResponse:
    def __init__(self, payload, status=200, headers=None):
        self._payload = payload
        self.status = status
        self.headers = headers or {"X-Test": "1"}

    def read(self):
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class CheckAndRenderTests(unittest.TestCase):
    def test_as_dict(self):
        c = g.Check("n", "PASS", "d")
        self.assertEqual(c.as_dict(), {"name": "n", "status": "PASS", "detail": "d"})

    def test_render_table_summary(self):
        text = g.render_table([g.Check("a", "PASS", "x"), g.Check("b", "SKIP", "y")])
        self.assertIn("汇总: PASS 1 / FAIL 0 / SKIP 1", text)
        self.assertIn("PASS", text)
        self.assertIn("SKIP", text)

    def test_render_table_counts_fail(self):
        text = g.render_table(
            [g.Check("a", "PASS", "x"), g.Check("b", "FAIL", "y"), g.Check("c", "SKIP", "z")]
        )
        self.assertIn("汇总: PASS 1 / FAIL 1 / SKIP 1", text)


class RunChecksTests(unittest.TestCase):
    @mock.patch.object(g, "http_get", side_effect=fake_http_get)
    def test_all_checks_pass_with_token(self, _mock_get):
        results = g.run_checks(["octocat/Hello-World"], "ghp_dummy")
        # 1 次账号 + 1 次搜索 + 5 次仓库检查
        self.assertEqual(len(results), 7)
        self.assertEqual(results[0].name, "授权账号 / GET /user")
        self.assertEqual(results[0].status, "PASS")
        self.assertIn("octocat", results[0].detail)
        self.assertTrue(all(c.status == "PASS" for c in results))

    @mock.patch.object(g, "http_get", side_effect=fake_http_get)
    def test_anonymous_skips_auth(self, _mock_get):
        results = g.run_checks(["octocat/Hello-World"], None)
        # 1 次账号（SKIP）+ 1 次搜索 + 5 次仓库检查
        self.assertEqual(len(results), 7)
        self.assertEqual(results[0].status, "SKIP")
        self.assertTrue(all(c.status == "PASS" for c in results[1:]))

    @mock.patch.object(g, "http_get", side_effect=fake_http_get)
    def test_installation_token_skips_auth_without_request(self, mock_get):
        results = g.run_checks(["octocat/Hello-World"], "ghs_dummy")
        self.assertEqual(results[0].status, "SKIP")
        self.assertIn("ghs_", results[0].detail)
        urls = [call.args[0] for call in mock_get.call_args_list]
        self.assertFalse(any(u.endswith("/user") for u in urls), urls)

    @mock.patch.object(g, "http_get", side_effect=fake_http_get)
    def test_multiple_repos(self, _mock_get):
        results = g.run_checks(["octocat/Hello-World", "octocat/Spoon-Knife"], None)
        # 1 次账号 + 1 次搜索 + 2 个仓库 × 5 次检查
        self.assertEqual(len(results), 12)
        self.assertEqual(sum(1 for c in results if c.name.startswith("[octocat/Spoon-Knife]")), 5)

    @mock.patch.object(g, "http_get", side_effect=urllib.error.URLError("boom"))
    def test_network_failure_marks_fail(self, _mock_get):
        results = g.run_checks(["octocat/Hello-World"], None)
        self.assertTrue(any(c.status == "FAIL" for c in results))
        self.assertTrue(all("网络错误" in c.detail for c in results if c.status == "FAIL"))

    @mock.patch.object(g, "http_get", side_effect=fake_http_get)
    def test_http_error_marks_only_affected_check(self, mock_get):
        def flaky(url, token=None):
            if "/pulls" in url:
                raise urllib.error.HTTPError(
                    url, 403, "Forbidden", {}, io.BytesIO(b'{"message": "Forbidden"}')
                )
            return fake_http_get(url, token)

        mock_get.side_effect = flaky
        results = g.run_checks(["octocat/Hello-World"], None)
        statuses = {c.name: c.status for c in results}
        self.assertEqual(statuses["[octocat/Hello-World] Pull Request"], "FAIL")
        self.assertEqual(statuses["[octocat/Hello-World] 文件内容"], "PASS")

    @mock.patch.object(g, "http_get", side_effect=fake_http_get)
    def test_invalid_repo_format(self, _mock_get):
        results = g.run_checks(["invalid-repo"], None)
        statuses = {c.name: c.status for c in results}
        self.assertEqual(statuses["仓库搜索 / GET /search/repositories"], "FAIL")
        self.assertEqual(statuses["仓库参数 invalid-repo"], "FAIL")

    @mock.patch.object(g, "http_get", side_effect=fake_http_get)
    def test_token_is_sent_as_bearer(self, mock_get):
        g.run_checks(["octocat/Hello-World"], "tok_123")
        self.assertTrue(all(call.args[1] == "tok_123" for call in mock_get.call_args_list))


class HttpTests(unittest.TestCase):
    def test_http_get_uses_get_and_bearer(self):
        with mock.patch.object(
            g.request, "urlopen", return_value=FakeResponse(b'{"ok": true}')
        ) as mock_open:
            status, headers, body = g.http_get("https://api.github.com/x", "tok")
        self.assertEqual(status, 200)
        self.assertEqual(headers["X-Test"], "1")
        self.assertEqual(body, {"ok": True})
        req = mock_open.call_args.args[0]
        self.assertEqual(req.get_method(), "GET")
        self.assertEqual(req.get_header("Authorization"), "Bearer tok")
        self.assertEqual(req.get_header("User-agent"), g.USER_AGENT)

    def test_http_get_without_token_omits_authorization(self):
        with mock.patch.object(g.request, "urlopen", return_value=FakeResponse(b"{}")) as mock_open:
            g.http_get("https://api.github.com/x")
        req = mock_open.call_args.args[0]
        self.assertIsNone(req.get_header("Authorization"))

    def test_http_get_non_json_body_is_returned_as_text(self):
        with mock.patch.object(g.request, "urlopen", return_value=FakeResponse(b"plain text")):
            _, _, body = g.http_get("https://api.github.com/x")
        self.assertEqual(body, "plain text")

    def test_http_get_empty_body(self):
        with mock.patch.object(g.request, "urlopen", return_value=FakeResponse(b"")):
            _, _, body = g.http_get("https://api.github.com/x")
        self.assertIsNone(body)


class ErrorFormattingTests(unittest.TestCase):
    def test_friendly_error_http_with_json_message(self):
        exc = urllib.error.HTTPError(
            "https://api.github.com/x",
            403,
            "Forbidden",
            {},
            io.BytesIO(b'{"message": "Resource not accessible by integration"}'),
        )
        self.assertEqual(
            g.friendly_error(exc),
            "HTTP 403: Resource not accessible by integration",
        )

    def test_friendly_error_http_without_body(self):
        exc = urllib.error.HTTPError("https://api.github.com/x", 404, "Not Found", {}, io.BytesIO(b""))
        self.assertEqual(g.friendly_error(exc), "HTTP 404")

    def test_friendly_error_url_error(self):
        self.assertIn("网络错误", g.friendly_error(urllib.error.URLError("timed out")))

    def test_friendly_error_other_exception(self):
        self.assertEqual(g.friendly_error(ValueError("oops")), "ValueError: oops")


class MainTests(unittest.TestCase):
    @mock.patch.object(g, "run_checks", return_value=[g.Check("a", "PASS", "d")])
    def test_main_json_output_and_exit_zero(self, _mock_run):
        buf = io.StringIO()
        with mock.patch.object(sys, "argv", ["prog", "--json"]), mock.patch("sys.stdout", buf):
            code = g.main()
        self.assertEqual(code, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["version"], g.VERSION)
        self.assertEqual(payload["passed"], 1)
        self.assertEqual(payload["failed"], 0)
        self.assertEqual(payload["skipped"], 0)
        self.assertEqual(payload["checks"][0]["name"], "a")

    @mock.patch.object(g, "run_checks", return_value=[g.Check("a", "FAIL", "e")])
    def test_main_returns_one_on_failure(self, _mock_run):
        with mock.patch.object(sys, "argv", ["prog"]), mock.patch("sys.stdout", io.StringIO()):
            self.assertEqual(g.main(), 1)

    @mock.patch.object(g, "run_checks", return_value=[g.Check("a", "SKIP", "s")])
    def test_main_skip_only_is_success(self, _mock_run):
        with mock.patch.object(sys, "argv", ["prog"]), mock.patch("sys.stdout", io.StringIO()):
            self.assertEqual(g.main(), 0)

    @mock.patch.object(g, "run_checks", return_value=[])
    def test_main_passes_repo_and_token_env(self, mock_run):
        buf = io.StringIO()
        with mock.patch.dict(os.environ, {"MY_TOKEN": "abc"}, clear=False), \
                mock.patch.object(sys, "argv", ["prog", "--repo", "a/b", "--repo", "c/d", "--token-env", "MY_TOKEN"]), \
                mock.patch("sys.stdout", buf):
            g.main()
        mock_run.assert_called_once_with(["a/b", "c/d"], "abc")

    def test_version_constant_semver(self):
        parts = g.VERSION.split(".")
        self.assertEqual(len(parts), 3)
        self.assertTrue(all(p.isdigit() for p in parts))


if __name__ == "__main__":
    unittest.main()
