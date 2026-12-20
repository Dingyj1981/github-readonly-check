# 更新日志

本项目的所有重要变更都会记录在此文件中。

格式遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [Unreleased]

### 变更

- CI 测试矩阵改为 Python 3.9、3.10、3.12、3.13，移除已达生命周期的 Python 3.8（`actions/setup-python` 在 `ubuntu-latest` 上无法安装 3.8）；最低支持版本同步调整为 3.9。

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
