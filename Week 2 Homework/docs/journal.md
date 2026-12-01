# 开发日志

## 2026-12-01

- 检查桌面上的「小白」目录和本机 Miniconda。`temp` 使用 Python 3.10.20，项目依赖集中在 `requirements.txt`。
- 核对 Clarivate OpenAPI 的接口、分页和响应。DOI 官方类型为字符串，解析兼容列表。免费试用可能缺少被引次数，脚本保留缺失与 0 的差别。
- 新材料确认使用 SerpApi，并要求 CSV 保留检索词、来源和时间。对照 SerpApi 官方文档选用 `inline_links.cited_by.total`。
- Scholar 支持用中文查询，WoS 可另传带英文同义词的高级检索式。README 起始文献核对自期刊和清华大学论文库。
- 使用 `temp` 运行 22 个模拟测试，全部通过。两个 Key 为空，真实接口留待配置后联调。

### 真实 API 联调

- 使用本地配置，在 Miniconda `temp` 运行两源真实请求。以「一级市场股权投资政府引导基金」检索，Google Scholar 首批返回 20 条，Web of Science 中文原词返回 0 条。WoS 使用含英文同义词的扩展检索式后，首批返回 25 条，均有 DOI 和被引次数字段。
- 增补本地凭据、缓存与构建产物的 Git 忽略规则。确认 `.env` 和三份实测产物均被忽略，公开配置模板可跟踪。

## 2026-12-02

- 将脚本、配置、本地结果和测试移入 `Week 2 Homework`。核对原有三份 CSV 及 `.env` 内容一致，密钥文件权限保持原值，新目录仍受 Git 忽略规则覆盖。
- 在 45 条双源题录中按 DOI 和规范标题排查重复，并结合出版社页面选取 7 篇文献撰写综合摘要。增加 UTF-8 JSONL，为 Week 3 保留公开题录、来源和转述证据。
- 对照课程 Skill Creator，交付 Codex 项目技能 `my-paper-search`。补充 arXiv 与三源统一入口，按次保存结果。通过技能格式检查与 25 项测试。
- 用中文主题真实运行三源，各限 5 条。Google Scholar 返回 5 条，arXiv 和 WoS 返回 0 条，三个请求均成功。用 `large language model` 单独验证 arXiv，返回 5 条带摘要的题录。之前 WoS 英文扩展的 25 条仍留存。现场新会话的自动触发与同学互测待课程实地验证。
