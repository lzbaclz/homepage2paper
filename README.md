# homepage2paper

把作者主页（或任意学术页面）里的论文 PDF 自动找出来并下载到本地。

## 当前实现状态

- P0: 已完成（CLI、抓取、条目抽取、主页直链 PDF 命中下载、结果文件输出）
- P1: 已完成（标题清洗、Bing provider 接口抽象、搜索回填仅对缺失 PDF 条目触发）
- P2: 已完成（URL/文件去重、下载完整性校验、重试退避、异常分类、缓存、trace 日志）
- P3: 未实现（批处理/断点续跑/统计报表等增强项）

## 安装

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
```

## CLI

```bash
homepage2paper run --url <URL> --out <DIR>
```

示例：

```bash
homepage2paper run --url "https://example.com/~author/publications" --out ./output
```

## 配置（ENV 或配置文件）

支持 `--config <json-file>`（可选），并可被 ENV 覆盖：

- `H2P_TIMEOUT`：请求超时秒数
- `H2P_CONCURRENCY`：并发数
- `H2P_SEARCH_API_KEY`：Bing Search API Key（可空）
- `H2P_RETRIES`：重试次数
- `H2P_BACKOFF_BASE`：指数退避基础秒数
- `H2P_MIN_PDF_BYTES`：最小 PDF 体积阈值
- `H2P_SEARCH_MAX_RESULTS`：单次搜索结果条数
- `H2P_SEARCH_MAX_ATTEMPTS`：搜索回填尝试次数

无 API key 时，搜索 provider 自动降级为 no-op，不会崩溃；缺失 PDF 条目会进入失败输出并标注 `no_result`。

## 输出结构

运行后 `<DIR>` 下至少包含：

- `results.json`：全量结果
- `failed.json`：失败结果
- `summary.csv`：汇总表
- `downloads/<domain>/<year-or-unknown>/*.pdf`：下载文件
- `.cache/search/*.json`：搜索缓存

每条记录包含：

- `title`
- `source_link`
- `resolution_method`（`direct_homepage` / `search_fallback` / `failed`）
- `status`
- `failure_reason`（失败时）
- 以及 `trace_id`、`file_sha256`、`output_path` 等辅助字段

## 处理链路

1. 抓取输入页面（UA + timeout + retry + backoff）。
2. 抽取 publication 条目（`li/article` 等块级候选）。
3. 优先命中主页直链 PDF（后缀/锚文本 + HEAD/GET 校验）。
4. 仅对缺失 PDF 条目执行搜索回填（Bing provider 接口，可扩展）。
5. 下载并校验 PDF（`Content-Type` 或 `%PDF-` + 最小大小）。
6. URL 去重 + 文件哈希去重。
7. 写出结构化结果文件。

## 测试

```bash
pytest -q
```

覆盖：

- 单元：`title_cleaner`、`pdf_detector`、`file_namer`
- 集成：HTML fixture 抽取 + mock 搜索回填
- E2E 冒烟：CLI + 本地 mock 站点（含 PDF 下载与结果文件校验）