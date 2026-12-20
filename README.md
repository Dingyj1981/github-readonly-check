# GitHub Read-Only Check

[![CI](https://github.com/Dingyj1981/github-readonly-check/actions/workflows/ci.yml/badge.svg)](https://github.com/Dingyj1981/github-readonly-check/actions/workflows/ci.yml)
[![Read-Only Check](https://github.com/Dingyj1981/github-readonly-check/actions/workflows/readonly-check.yml/badge.svg)](https://github.com/Dingyj1981/github-readonly-check/actions/workflows/readonly-check.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Release](https://img.shields.io/github/v/release/Dingyj1981/github-readonly-check?label=release)](https://github.com/Dingyj1981/github-readonly-check/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> 一条命令验证 GitHub 只读链路是否可用——只发 `GET`，绝不修改你的仓库。

## 目录

- [简介](#简介)
- [特性](#特性)
- [工作原理](#工作原理)
- [环境要求](#环境要求)
- [快速开始](#快速开始)
- [命令行参数](#命令行参数)
- [环境变量与令牌](#环境变量与令牌)
- [输出说明](#输出说明)
- [检查项明细](#检查项明细)
- [退出码](#退出码)
- [JSON 输出](#json-输出)
- [在 CI 中定时巡检](#在-ci-中定时巡检)
- [安全与权限说明](#安全与权限说明)
- [常见问题](#常见问题)
- [项目结构](#项目结构)
- [开发与测试](#开发与测试)
- [贡献与行为准则](#贡献与行为准则)
- [许可证](#许可证)

## 简介

`github-readonly-check` 是一个零依赖的 Python 命令行工具，用于快速确认当前环境对 GitHub 的**只读访问**是否正常。它依次调用 GitHub REST API 的只读接口，检查账号身份（可选）、仓库元数据、文件内容、分支列表、提交记录、Pull Request 和仓库搜索，并以清晰的表格或 JSON 形式汇报结果。

它适合以下场景：

- 新机器 / 新环境接入 GitHub 后，一键确认只读链路是否打通；
- 排查「能读公开仓库，但读不到私有仓库」这类权限问题；
- 在 CI 中定时巡检 GitHub API 可达性与令牌只读权限；
- 作为「最小权限」实践示例：整个工具只发 `GET` 请求。

## 特性

- **严格只读**：所有网络请求均为 HTTP `GET`，不存在创建、修改、删除或合并操作。
- **零第三方依赖**：只用 Python 标准库（`urllib`、`argparse`、`json` 等），克隆即可运行。
- **覆盖全面**：一次运行检查 7 类只读能力，单项失败不影响其他项。
- **可机读**：`--json` 输出 + 明确退出码，方便接入脚本或流水线。
- **私有仓库可选**：通过只读令牌即可检查有权限访问的私有仓库。
- **令牌安全**：令牌只从环境变量读取，不写入输出；错误信息不会回显令牌。
- **自动巡检**：内置 GitHub Actions 定时工作流，每天自动跑一遍。

## 工作原理

脚本只访问 `https://api.github.com`，每次运行默认发起 6 次 `GET` 请求（1 次搜索 + 5 次仓库检查）：

```text
GET /user                                   （仅在提供可用令牌时）
GET /search/repositories?q=repo:owner/repo
GET /repos/{owner}/{repo}
GET /repos/{owner}/{repo}/contents/README    （自动回退 README.md / readme.md）
GET /repos/{owner}/{repo}/branches?per_page=100
GET /repos/{owner}/{repo}/commits?per_page=3
GET /repos/{owner}/{repo}/pulls?state=all&per_page=2
```

每个结果标记为：

| 状态 | 含义 |
| --- | --- |
| `PASS` | 请求成功且返回内容符合预期 |
| `FAIL` | 请求失败或返回不符合预期（如 401/403/404、网络错误） |
| `SKIP` | 未执行（例如未提供令牌时的账号校验） |

## 环境要求

- Python **3.10 及以上**（开发与测试使用 Python 3.13）
- 可访问 `https://api.github.com` 的网络
- 无需安装任何第三方包

## 快速开始

### 1. 获取代码

```bash
git clone https://github.com/Dingyj1981/github-readonly-check.git
cd github-readonly-check
```

### 2. 运行匿名只读检查（公开仓库）

```bash
python scripts/github_readonly_check.py
```

默认检查 `octocat/Hello-World`，无需任何令牌。输出示例：

```text
检查项                                 结果    详情
--------------------------------------------------------------------------------------------
授权账号 / GET /user                    SKIP  未提供 GITHUB_TOKEN，按匿名公开只读模式检查 (0.00s)
仓库搜索 / GET /search/repositories     PASS  repo:octocat/Hello-World 命中 1 个仓库 (0.87s)
[octocat/Hello-World] 仓库元数据         PASS  octocat/Hello-World (public)，默认分支 master (0.67s)
[octocat/Hello-World] 文件内容          PASS  读取 README 成功，SHA 980a0d5f19a6 (0.56s)
[octocat/Hello-World] 分支列表          PASS  3 个分支: master, octocat-patch-1, test (0.61s)
[octocat/Hello-World] 提交记录          PASS  取到最近 3 条提交，最新 7fd1a60b01f9 (0.62s)
[octocat/Hello-World] Pull Request      PASS  取到 2 个 PR: #12025 Added my first open source contribution; #12012 Add my first fork contribution (0.87s)
--------------------------------------------------------------------------------------------
汇总: PASS 6 / FAIL 0 / SKIP 1
```

退出码为 `0` 表示全部通过。

### 3. 带令牌检查账号与私有仓库

```bash
# Linux / macOS
GITHUB_TOKEN=github_pat_xxx python scripts/github_readonly_check.py --repo your-name/your-private-repo

# Windows PowerShell
$env:GITHUB_TOKEN = "github_pat_xxx"
python scripts/github_readonly_check.py --repo your-name/your-private-repo
```

提供令牌后，脚本会额外校验 `GET /user`，并显示令牌的 OAuth scopes（若 API 返回该响应头）。

## 命令行参数

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--repo owner/repo` | `octocat/Hello-World` | 要检查的仓库，可重复指定多个；例如 `--repo a/b --repo c/d` |
| `--token-env NAME` | 自动读取 `GITHUB_TOKEN`，其次 `GH_TOKEN` | 从指定环境变量读取令牌 |
| `--json` | 关闭 | 以 JSON 格式输出结果 |
| `--version` | — | 打印版本号并退出 |
| `-h, --help` | — | 显示帮助信息 |

示例：

```bash
# 同时检查多个仓库
python scripts/github_readonly_check.py --repo octocat/Hello-World --repo python/cpython

# 机器可读输出
python scripts/github_readonly_check.py --json

# 从自定义环境变量读取令牌
python scripts/github_readonly_check.py --token-env MY_GH_TOKEN
```

## 环境变量与令牌

| 变量 | 作用 |
| --- | --- |
| `GITHUB_TOKEN` | 首选令牌；未设置 `--token-env` 时优先读取它 |
| `GH_TOKEN` | 备选令牌；`GITHUB_TOKEN` 未设置时读取它 |

令牌按推荐顺序选择：

1. **细粒度个人访问令牌（Fine-grained PAT）**：只授予只读权限即可满足本工具全部检查：

   | 仓库权限 | 级别 | 用途 |
   | --- | --- | --- |
   | `Metadata`（元数据） | Read-only | 必选；仓库元数据、搜索 |
   | `Contents`（内容） | Read-only | 读取 README / 文件内容、分支、提交 |
   | `Pull requests`（拉取请求） | Read-only | 列出 Pull Request |

   访问范围选择「公开仓库」即可；需要检查私有仓库时，再把对应仓库加入授权范围。

2. **经典个人访问令牌（Classic PAT）**：私有仓库需要 `repo`；仅公开仓库可用 `public_repo`。

3. **不提供令牌**：匿名模式，仅能检查公开仓库，受每小时 60 次/IP 的速率限制。

> **安全提示**：令牌只通过 `Authorization: Bearer <token>` 发送给 `api.github.com`，不会被打印或写入任何输出文件。请勿在共享终端中把令牌直接写进命令行历史，建议使用环境变量或 CI Secrets。

## 输出说明

- 表格模式：每行一个检查项，包含检查项名称、结果（`PASS`/`FAIL`/`SKIP`）、详情与耗时；最后一行汇总数量。
- JSON 模式：输出包含 `version`、`checks`、`passed`、`failed`、`skipped` 字段，便于程序解析。
- 单项检查发生异常时会被捕获并标记为 `FAIL`，不会中断其余检查。

## 检查项明细

| 检查项 | 调用接口 | 判定标准 | 匿名可用 |
| --- | --- | --- | --- |
| 授权账号 | `GET /user` | 返回登录名；提供令牌且非 `ghs_` 安装令牌时执行 | 否（SKIP） |
| 仓库搜索 | `GET /search/repositories?q=repo:owner/name` | 返回合法 JSON，`total_count ≥ 0` | 是 |
| 仓库元数据 | `GET /repos/{owner}/{repo}` | 返回仓库对象，读取可见性与默认分支 | 公开仓库可用 |
| 文件内容 | `GET /repos/{owner}/{repo}/contents/README` | 成功读取 README / README.md / readme.md 之一 | 公开仓库可用 |
| 分支列表 | `GET /repos/{owner}/{repo}/branches` | 返回分支数组 | 公开仓库可用 |
| 提交记录 | `GET /repos/{owner}/{repo}/commits` | 返回提交数组 | 公开仓库可用 |
| Pull Request | `GET /repos/{owner}/{repo}/pulls?state=all` | 返回 PR 数组 | 公开仓库可用 |

说明：

- GitHub App 安装令牌（前缀 `ghs_`，如 GitHub Actions 内置的 `GITHUB_TOKEN`）无法调用 `GET /user`，脚本会将其标记为 `SKIP` 而不是 `FAIL`，并继续执行仓库检查；这类令牌只能访问其被安装的仓库，不能检查其他仓库。
- 空仓库（没有任何提交）会让文件、分支、提交等检查失败，这是预期行为。

## 退出码

| 退出码 | 含义 |
| --- | --- |
| `0` | 所有已执行检查通过（`SKIP` 不计为失败） |
| `1` | 至少一项检查为 `FAIL` |
| `2` | 命令行参数错误（由 `argparse` 返回） |

可直接用于脚本判断：

```bash
if python scripts/github_readonly_check.py --json > result.json; then
    echo "GitHub 只读链路正常"
else
    echo "GitHub 只读链路异常，请查看 result.json"
fi
```

## JSON 输出

`python scripts/github_readonly_check.py --json` 示例（省略部分内容）：

```json
{
  "version": "1.0.0",
  "checks": [
    {
      "name": "授权账号 / GET /user",
      "status": "SKIP",
      "detail": "未提供 GITHUB_TOKEN，按匿名公开只读模式检查 (0.00s)"
    },
    {
      "name": "仓库搜索 / GET /search/repositories",
      "status": "PASS",
      "detail": "repo:octocat/Hello-World 命中 1 个仓库 (0.87s)"
    }
  ],
  "passed": 6,
  "failed": 0,
  "skipped": 1
}
```

## 在 CI 中定时巡检

仓库内置两个 GitHub Actions 工作流：

| 工作流 | 文件 | 触发条件 | 作用 |
| --- | --- | --- | --- |
| `CI` | `.github/workflows/ci.yml` | `push` / `pull_request` 到 `main` | 在 Python 3.10、3.12、3.13 上执行语法检查与单元测试 |
| `Read-Only Check` | `.github/workflows/readonly-check.yml` | 每天 `00:00 UTC`（北京时间 08:00）、手动触发、脚本变更时 | 以匿名方式跑一遍只读检查，确认 GitHub API 可达 |

手动触发 `Read-Only Check` 时，可以在 `repo` 输入框填写 `owner/repo` 指定要检查的仓库（留空则检查默认仓库）。

如果你要在其他地方定时运行，直接使用 cron 即可：

```cron
0 0 * * * cd /path/to/github-readonly-check && /usr/bin/python3 scripts/github_readonly_check.py --json >> readonly-check.log 2>&1
```

## 安全与权限说明

- **只读保证**：脚本中唯一的网络出口是 `http_get()`，硬编码 `method="GET"`；不包含任何 `POST`、`PUT`、`PATCH`、`DELETE` 调用。
- **最小权限**：匿名模式无需任何凭据；使用令牌时也只要求只读权限（见[环境变量与令牌](#环境变量与令牌)）。
- **令牌不落盘**：令牌仅保存在进程内存中，不写入日志或文件；错误信息只包含 HTTP 状态码与 GitHub 返回的 `message`。
- **无遥测**：脚本不向任何第三方服务上报数据，只请求 `api.github.com`。
- **速率限制**：未认证为 60 次/小时/IP；个人访问令牌为 5,000 次/小时；GitHub Actions 内置 `GITHUB_TOKEN` 通常为 1,000 次/小时/仓库。超限时 GitHub 返回 `403` 且 `message` 包含 `rate limit`，脚本会报告该信息。

### 关于「只读是否足够」

如果你只需要读取公开仓库内容：**匿名模式或只读令牌就已足够**，本脚本的默认运行即验证了这一点。

如果需要读取私有仓库：必须提供对该仓库有 `Contents: Read`（以及 `Pull requests: Read`）权限的令牌，并在 `--repo` 中指定该仓库。

如果需要成为「双向」（可推送、建仓、开 PR）：只读权限不够，还需 GitHub App / 令牌具备对应的 `Contents: Write`、`Administration: Write` 等权限，这超出了本工具的职责与请求范围。

## 常见问题

**Q1：报错 `403 Resource not accessible by integration` 是什么原因？**

当前令牌 / GitHub App 安装没有该操作所需的权限或仓库范围。常见于用安装令牌（`ghs_`）或未授权的 App 令牌去创建仓库、fork 或访问未授权仓库。本工具的正常只读检查在公开仓库上不需要写入权限；出现此错误时请检查令牌的权限范围与目标仓库是否正确。

**Q2：为什么不提供令牌时「授权账号」显示 SKIP？**

`GET /user` 必须携带有效令牌。匿名模式下脚本跳过该项并继续检查公开仓库，这是设计行为，不算失败。

**Q3：为什么提供了令牌，`GET /user` 仍然 SKIP？**

令牌以 `ghs_` 开头时属于 GitHub App 安装令牌（例如 GitHub Actions 内置的 `GITHUB_TOKEN`），GitHub 不允许此类令牌调用 `/user`。脚本会跳过账号校验，仓库检查仍会继续。

**Q4：报错 `404 Not Found`？**

- 匿名模式下访问私有仓库一定返回 404；
- 仓库名拼写错误，或令牌没有该仓库的访问权限；
- 安装令牌只对其安装的仓库有效。

**Q5：报错 `401 Bad credentials`？**

令牌无效、已过期或已被撤销，请重新生成。

**Q6：报错 `403 rate limit exceeded`？**

触发了 GitHub API 速率限制。匿名模式请稍后再试或配置只读令牌；认证模式下等待限额窗口重置即可。

**Q7：如何检查多个仓库？**

重复传入 `--repo` 即可：

```bash
python scripts/github_readonly_check.py --repo owner1/repo1 --repo owner2/repo2
```

每个仓库消耗 5 次请求（外加 1 次搜索），请注意速率限制。

## 项目结构

```text
github-readonly-check/
├── .github/
│   └── workflows/
│       ├── ci.yml                  # 语法检查 + 单元测试
│       └── readonly-check.yml      # 每日只读巡检
├── scripts/
│   └── github_readonly_check.py    # 主程序（零依赖，仅 GET）
├── tests/
│   └── test_github_readonly_check.py  # 单元测试（mock 网络）
├── .editorconfig
├── .gitattributes
├── .gitignore
├── CHANGELOG.md
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── LICENSE
├── README.md
└── SECURITY.md
```

## 开发与测试

```bash
# 运行单元测试（网络请求已 mock，不消耗 API 限额）
python -m unittest discover -s tests -v

# 语法检查
python -m py_compile scripts/github_readonly_check.py tests/test_github_readonly_check.py

# 本地实际运行一次公开只读检查
python scripts/github_readonly_check.py
```

代码风格要求见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 贡献与行为准则

欢迎提交 Issue 和 Pull Request。参与贡献前请阅读 [CONTRIBUTING.md](CONTRIBUTING.md) 与 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。安全漏洞请按 [SECURITY.md](SECURITY.md) 的方式私下报告。

## 许可证

本项目采用 [MIT License](LICENSE) 发布，版权所有 (c) 2026 Dingyj1981。
