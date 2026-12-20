# 贡献指南

感谢你考虑为 `github-readonly-check` 做出贡献！无论是报告问题、改进文档还是提交代码，都非常欢迎。

## 目录

- [行为准则](#行为准则)
- [报告问题](#报告问题)
- [提交代码](#提交代码)
- [开发环境](#开发环境)
- [编码规范](#编码规范)
- [提交信息规范](#提交信息规范)
- [Pull Request 检查清单](#pull-request-检查清单)

## 行为准则

参与本项目即表示你同意遵守 [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)。

## 报告问题

提交 Issue 时请尽量包含：

1. **问题描述**：期望行为与实际行为。
2. **复现步骤**：完整命令与参数（例如 `python scripts/github_readonly_check.py --repo owner/repo --json`）。
3. **环境信息**：操作系统、Python 版本（`python --version`）。
4. **输出结果**：粘贴脚本输出；**请务必删除其中可能包含的令牌、Cookie 等敏感信息**。

如果是安全问题，请不要公开提交 Issue，按 [SECURITY.md](SECURITY.md) 私下报告。

## 提交代码

1. Fork 本仓库并克隆到本地。
2. 从 `main` 创建分支，例如 `fix/readme-typo`、`feat/xxx`。
3. 完成修改并补充/更新测试与文档。
4. 确保本地测试全部通过。
5. 提交 Pull Request，说明改动目的与影响范围。

## 开发环境

- Python 3.8 及以上（推荐 3.12+）。
- 无需安装第三方依赖：本项目坚持「仅使用 Python 标准库」。

常用命令：

```bash
# 运行全部单元测试
python -m unittest discover -s tests -v

# 语法编译检查
python -m py_compile scripts/github_readonly_check.py tests/test_github_readonly_check.py

# 实际运行一次只读检查
python scripts/github_readonly_check.py

# 查看帮助与版本
python scripts/github_readonly_check.py --help
python scripts/github_readonly_check.py --version
```

## 编码规范

- 遵循 PEP 8；缩进 4 个空格；行宽尽量不超过 120 字符。
- **只读原则**：不得引入任何非 `GET` 的 GitHub API 请求；新增网络请求必须复用 `http_get()`，以保持只读保证可审计。
- **零依赖原则**：仅使用 Python 标准库；如确需第三方依赖，请先在 Issue 中讨论。
- **令牌安全**：不得在日志、异常信息或测试夹具中输出真实令牌；新增输出前请确认不会回显 `Authorization` 头。
- 公共函数与模块添加简洁的中文文档字符串；用户可见输出使用中文，保持与现有风格一致。
- 新增或修改行为时同步更新 `README.md` 与 `CHANGELOG.md` 的 `[Unreleased]` 部分。

## 提交信息规范

推荐使用 [Conventional Commits](https://www.conventionalcommits.org/zh-hans/v1.0.0/)：

```text
<type>(<scope>): <subject>

[optional body]

[optional footer]
```

常用 `type`：

| type | 说明 |
| --- | --- |
| `feat` | 新功能 |
| `fix` | 修复缺陷 |
| `docs` | 仅文档变更 |
| `test` | 新增或修改测试 |
| `ci` | CI 配置变更 |
| `refactor` | 不改变外部行为的重构 |
| `chore` | 杂项（构建、格式等） |

示例：`feat: 支持检查多个仓库`、`docs: 补充私有仓库令牌权限说明`。

## Pull Request 检查清单

- [ ] 已在本地运行 `python -m unittest discover -s tests -v` 且全部通过
- [ ] 新增/修改的行为有对应测试或说明
- [ ] 未引入任何非 `GET` 的 GitHub API 请求
- [ ] 未引入第三方依赖
- [ ] 未在代码、测试或文档中泄露任何令牌或个人信息
- [ ] 已更新 `README.md` 与 `CHANGELOG.md`（如适用）
- [ ] PR 描述清楚说明「改了什么、为什么改、如何验证」

再次感谢你的贡献！
