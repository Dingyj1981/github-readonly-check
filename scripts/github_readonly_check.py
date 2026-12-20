#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""GitHub 只读权限自检脚本（仅 GET，不做任何写操作）。

用途
----
每次需要确认 GitHub 只读链路是否正常时运行本脚本。它会用 GitHub REST API
依次检查：文件内容、仓库元数据、分支、提交、Pull Request、仓库搜索。

鉴权
----
- 不设置 GITHUB_TOKEN 时：以匿名方式检查公开仓库（每小时 60 次限额）。
- 设置 GITHUB_TOKEN（或 GH_TOKEN）时：额外校验当前授权账号，并可读取
  --repo 指定的私有仓库（需该令牌具备对应只读权限）。

用法
----
    python scripts/github_readonly_check.py
    python scripts/github_readonly_check.py --repo owner/repo
    set GITHUB_TOKEN=xxx && python scripts/github_readonly_check.py
    python scripts/github_readonly_check.py --json

退出码
------
0 = 所有检查通过（SKIP 不算失败）
1 = 至少一项检查失败
2 = 参数错误
"""

import argparse
import json
import os
import sys
import time
from urllib import error, parse, request

API = "https://api.github.com"
USER_AGENT = "workbuddy-github-readonly-check/1.0"
VERSION = "1.0.0"
DEFAULT_REPO = "octocat/Hello-World"
TIMEOUT = 20


class Check:
    def __init__(self, name, status, detail):
        self.name = name
        self.status = status  # PASS / FAIL / SKIP
        self.detail = detail

    def as_dict(self):
        return {"name": self.name, "status": self.status, "detail": self.detail}


def http_get(url, token=None):
    """唯一允许的请求方式：GET。返回 (status_code, headers, parsed_or_text)。"""
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": USER_AGENT,
    }
    if token:
        headers["Authorization"] = "Bearer " + token

    req = request.Request(url, headers=headers, method="GET")
    with request.urlopen(req, timeout=TIMEOUT) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        if not raw.strip():
            body = None
        else:
            try:
                body = json.loads(raw)
            except json.JSONDecodeError:
                body = raw
        return resp.status, dict(resp.headers), body


def friendly_error(exc):
    """把异常整理成一行可读信息，不泄露令牌。"""
    if isinstance(exc, error.HTTPError):
        msg = ""
        try:
            payload = json.loads(exc.read().decode("utf-8", errors="replace"))
            msg = payload.get("message", "")
        except Exception:
            pass
        return f"HTTP {exc.code}" + (f": {msg}" if msg else "")
    if isinstance(exc, error.URLError):
        return f"网络错误: {exc.reason}"
    return f"{type(exc).__name__}: {exc}"


def add(results, name, fn):
    started = time.time()
    try:
        status, detail = fn()
        results.append(Check(name, status, f"{detail} ({time.time() - started:.2f}s)"))
    except Exception as exc:  # 单项失败不中断整体检查
        results.append(Check(name, "FAIL", f"{friendly_error(exc)} ({time.time() - started:.2f}s)"))


def run_checks(repos, token):
    results = []

    # 1. 授权账号（仅在提供令牌时）
    def check_auth():
        if not token:
            return "SKIP", "未提供 GITHUB_TOKEN，按匿名公开只读模式检查"
        if token.startswith("ghs_"):
            return "SKIP", "检测到 GitHub App 安装令牌（ghs_），/user 不可用；继续执行仓库只读检查"
        _, headers, body = http_get(f"{API}/user", token)
        login = body.get("login", "?")
        scopes = headers.get("X-OAuth-Scopes") or headers.get("x-oauth-scopes") or "(未返回，可能为 App/细粒度令牌)"
        return "PASS", f"账号 {login}，OAuth scopes: {scopes}"

    add(results, "授权账号 / GET /user", check_auth)

    # 2. 仓库搜索
    valid_repos = [r for r in repos if len(r.split("/", 1)) == 2 and all(r.split("/", 1))]

    def check_search():
        if not valid_repos:
            raise RuntimeError("没有合法的 owner/repo 参数")
        owner, name = valid_repos[0].split("/", 1)
        q = parse.quote(f"repo:{owner}/{name}")
        _, _, body = http_get(f"{API}/search/repositories?q={q}", token)
        return "PASS", f"repo:{owner}/{name} 命中 {body.get('total_count', 0)} 个仓库"

    add(results, "仓库搜索 / GET /search/repositories", check_search)

    # 3. 逐个仓库检查只读接口
    for full in repos:
        if "/" not in full:
            results.append(Check(f"仓库参数 {full}", "FAIL", "格式应为 owner/repo"))
            continue
        owner, name = full.split("/", 1)
        base = f"{API}/repos/{parse.quote(owner)}/{parse.quote(name)}"

        def check_meta(owner=owner, name=name, base=base):
            _, _, body = http_get(base, token)
            vis = "private" if body.get("private") else "public"
            return "PASS", f"{body.get('full_name', owner + '/' + name)} ({vis})，默认分支 {body.get('default_branch', '?')}"

        def check_readme(base=base):
            last_exc = None
            for filename in ("README", "README.md", "readme.md"):
                try:
                    _, _, body = http_get(f"{base}/contents/{parse.quote(filename)}", token)
                    if isinstance(body, dict) and body.get("content") is not None:
                        return "PASS", f"读取 {filename} 成功，SHA {body.get('sha', '?')[:12]}"
                    if isinstance(body, list):
                        return "PASS", f"目录列表返回 {len(body)} 项"
                except Exception as exc:
                    last_exc = exc
            raise last_exc if last_exc else RuntimeError("未找到 README")

        def check_branches(base=base):
            _, _, body = http_get(f"{base}/branches?per_page=100", token)
            names = ", ".join(str(b.get("name")) for b in body[:3])
            more = "" if len(body) <= 3 else " ..."
            return "PASS", f"{len(body)} 个分支: {names}{more}"

        def check_commits(base=base):
            _, _, body = http_get(f"{base}/commits?per_page=3", token)
            latest = body[0].get("sha", "")[:12] if body else "-"
            return "PASS", f"取到最近 {len(body)} 条提交，最新 {latest}"

        def check_pulls(base=base):
            _, _, body = http_get(f"{base}/pulls?state=all&per_page=2", token)
            titles = "; ".join(f"#{p.get('number')} {p.get('title', '')}" for p in body)
            return "PASS", f"取到 {len(body)} 个 PR" + (f": {titles}" if titles else "")

        add(results, f"[{full}] 仓库元数据", check_meta)
        add(results, f"[{full}] 文件内容", check_readme)
        add(results, f"[{full}] 分支列表", check_branches)
        add(results, f"[{full}] 提交记录", check_commits)
        add(results, f"[{full}] Pull Request", check_pulls)

    return results


def render_table(results):
    name_w = max([len(c.name) for c in results] + [10])
    lines = []
    lines.append(f"{'检查项'.ljust(name_w)}  {'结果':<4}  详情")
    lines.append("-" * (name_w + 8 + 50))
    for c in results:
        lines.append(f"{c.name.ljust(name_w)}  {c.status:<4}  {c.detail}")
    failed = [c for c in results if c.status == "FAIL"]
    passed = [c for c in results if c.status == "PASS"]
    skipped = [c for c in results if c.status == "SKIP"]
    lines.append("-" * (name_w + 8 + 50))
    lines.append(f"汇总: PASS {len(passed)} / FAIL {len(failed)} / SKIP {len(skipped)}")
    return "\n".join(lines)


def main():
    # Windows 控制台编码兼容
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    parser = argparse.ArgumentParser(description="GitHub 只读权限自检（仅 GET 请求）")
    parser.add_argument(
        "--repo",
        action="append",
        default=None,
        help="要检查的仓库 owner/repo，可重复指定；默认 octocat/Hello-World",
    )
    parser.add_argument(
        "--token-env",
        default=None,
        help="从指定环境变量读取令牌；默认优先 GITHUB_TOKEN，其次 GH_TOKEN",
    )
    parser.add_argument("--json", action="store_true", help="以 JSON 输出结果")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    args = parser.parse_args()

    token = None
    if args.token_env:
        token = os.environ.get(args.token_env)
    else:
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

    repos = args.repo or [DEFAULT_REPO]
    results = run_checks(repos, token)

    if args.json:
        print(json.dumps(
            {
                "version": VERSION,
                "checks": [c.as_dict() for c in results],
                "passed": sum(c.status == "PASS" for c in results),
                "failed": sum(c.status == "FAIL" for c in results),
                "skipped": sum(c.status == "SKIP" for c in results),
            },
            ensure_ascii=False,
            indent=2,
        ))
    else:
        print(render_table(results))

    return 1 if any(c.status == "FAIL" for c in results) else 0


if __name__ == "__main__":
    sys.exit(main())
