# 更新日志

本项目的所有重要变更都会记录在此文件中。

格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### 变更

- CI 测试矩阵调整为 Python 3.10、3.12、3.13，移除 `ubuntu-latest`（Ubuntu 26.04）无法通过 `actions/setup-python` 安装的 Python 3.8/3.9；最低支持版本相应调整为 3.10。
- 两个工作流中的 `actions/checkout` 升级到 v5、`actions/setup-python` 升级到 v6（Node.js 24 运行时）。

### 仓库

- 完善仓库元数据：添加项目描述与 topics（`github`、`github-api`、`python`、`cli`、`readonly`、`devtools`、`connectivity-check`、`zero-dependencies`），关闭 Wiki / Projects / Discussions；创建 `v1.0.0` 标签与 Release，并在 README 增加 Release 徽章。

## [1.0.0] - 2026-12-20

### 新增

- 新增 `scripts/github_readonly_check.py`：零依赖的 GitHub 只读权限自检脚本（仅发 `GET` 请求）。
- 支持检查：授权账号、仓库元数据、文件内容（README）、分支列表、提交记录、Pull Request、仓库搜索。
- 支持匿名公开只读模式，以及通过 `GITHUB_TOKEN` / `GH_TOKEN` 校验账号与私有仓库。
- 支持 `--repo owner/repo`（可重复）、`--token-env`、`--json`、`--version`。
- 支持 `PASS` / `FAIL` / `SKIP` 三态输出、分项计时与汇总；单项失败不中断整体检查。
- 新增单元测试（mock 网络，不消耗 API 限额）与 GitHub Actions CI 工作流。
- 新增每日定时只读巡检工作流 `Read-Only Check`。
- 完善项目文档：README、CONTRIBUTING、CODE_OF_CONDUCT、SECURITY、LICENSE（MIT）。
