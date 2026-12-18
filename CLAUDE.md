# 项目规则：生化大作业

- 本文件与 `CLAUDE.md` 正文保持一致，修改时同时更新。
- 开工前依次读 `README.md`、`docs/STATUS.md`、最新的 `docs/{mm-dd} *.md` 计划。
- 生化内容以课程教材 Lehninger 6th 与课件为准；AI 起草的反应、酶和调控须注明教材出处并经人工核对。
- 网络学堂查询与下载用 `learn`（thulearn-cli skill）；Claude Code 沙箱读不到 Chrome 会话，需在 Terminal 面板运行。
- 截止时间按北京时间计算，换算美东时注意时差。
- 保留 AI 使用记录（提示词、agent 会话摘要），报告第 5 项需要。
- 数据只改 `data/` 下的文件；`web/data.js` 和 `dist/` 由 `tools/build.py` 生成，不手改。
- 提交前运行 `python3 tools/build.py --check --require-complete all`，最后一行是 `OK` 才提交；加内容的流程见 `CONTRIBUTING.md`。
- 新通路用 `tools/new_map.py`（按 spec 生成）或 `tools/import_escher.py`（导入手画地图）加入，不直接手写地图 JSON。
- 本项目没有计算任务：校验脚本和静态网页预览在本机运行，不用上 UF 集群。
- macOS 的无头网页测试、截图和录制（包括临时脚本）用 `tools/headless_chrome.mjs` 的 `withChrome` 启动 Chrome for Testing。不要用日常 Chrome 跑无头任务，以免接走其他应用的链接。
- 每位组员的 AI 使用记录写在 `docs/ai-log/` 下各自的文件里。
