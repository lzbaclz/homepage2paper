# homepage2paper

从作者主页或学术页面中提取论文条目，优先发现 PDF 直链并下载到本地；缺失 PDF 时，可选用 Bing 搜索做回填。

## 功能

- 输入一个主页 URL，抽取页面中的论文候选条目
- 优先识别主页或子页面上的 PDF 链接并下载
- 支持同域“出版物相关子页面”自动跟进抓取
- 对候选 PDF 做基本校验：`Content-Type` 或 PDF 文件头
- 输出结构化结果：成功、失败、来源方式、失败原因
- 支持 URL 去重和文件哈希去重
- 可选使用 Bing API 做搜索回填

## 安装

```bash
pip install -e .
```

开发测试依赖：

```bash
pip install -e ".[dev]"
```

## 快速开始

基本用法：

```bash
homepage2paper run --url <URL> --out <DIR>
```

示例：

```bash
homepage2paper run --url https://www.cs.cmu.edu/~jbigham/ --out ./downloads
```

关闭子页面抓取：

```bash
homepage2paper run --url https://example.com/ --out ./downloads --no-sub-pages
```

限制子页面抓取范围：

```bash
homepage2paper run --url https://example.com/ --out ./downloads --max-sub-pages 30 --max-crawl-depth 3
```

## 输入与输出

输入：

- `--url`：作者主页或学术页面 URL
- `--out`：输出目录
- `--no-sub-pages`：只抓当前页面，不跟进子页面
- `--max-sub-pages`：最多抓取多少个相关子页面
- `--max-crawl-depth`：子页面抓取深度

输出：

- `<out>/results.json`：全量结果
- `<out>/failed.json`：失败结果
- `<out>/<domain>/<year>/xxx.pdf`：下载的 PDF 文件

`results.json` 中每条记录包含这些字段：

- `title`
- `source_url`
- `resolution_method`
- `status`
- `pdf_path`
- `failure_reason`
- `failure_detail`

其中 `resolution_method` 目前可能是：

- `direct_homepage`
- `search_fallback`
- `failed`

## 配置

支持的环境变量：

- `HOMEPAGE2PAPER_TIMEOUT`：请求超时，默认 `30`
- `HOMEPAGE2PAPER_MAX_RETRIES`：最大重试次数，默认 `3`
- `HOMEPAGE2PAPER_CONCURRENCY`：预留并发参数，默认 `3`
- `BING_SEARCH_API_KEY`：Bing 搜索 API Key
- `HOMEPAGE2PAPER_FOLLOW_SUB_PAGES`：是否启用子页面抓取，默认 `1`
- `HOMEPAGE2PAPER_MAX_SUB_PAGES`：最大子页面数，默认 `20`
- `HOMEPAGE2PAPER_MAX_CRAWL_DEPTH`：最大抓取深度，默认 `2`

## 实现逻辑

主流程：

1. 读取 CLI 参数和环境变量，生成运行配置。
2. 抓取主页 HTML；默认会额外发现并抓取同域内和论文相关的子页面。
3. 从 HTML 中提取论文候选条目，解析标题、年份和外链。
4. 优先从候选条目中的链接识别 PDF，并验证是否真的是 PDF。
5. 如果主页没有 PDF 且配置了 Bing API Key，则按标题构造搜索 query，尝试从搜索结果中回填 PDF。
6. 下载 PDF，做大小和文件头校验，按域名和年份落盘。
7. 输出 `results.json` 和 `failed.json`。

子页面抓取的目标链接主要靠启发式判断，包括：

- `publications`
- `papers`
- `research`
- `pub`
- 年份路径，如 `/2024/`

## 目录结构

```text
homepage2paper/
  homepage2paper/
    cli.py                # CLI 入口
    config.py             # 运行配置
    models.py             # 数据模型
    pipeline.py           # 主流程编排
    fetcher/              # HTTP 抓取、子页面爬取
    parser/               # 页面解析、论文抽取、标题清洗
    resolver/             # PDF 检测、搜索回填
    downloader/           # PDF 下载、命名、去重
    storage/              # 结果文件写出
    utils/                # 日志、URL 处理、重试
  tests/
    fixtures/             # HTML 测试夹具
    test_*.py             # 单测、集成测试、mock E2E
```

## 当前状态

当前仓库已经实现：

- CLI 运行入口
- 静态页面抓取
- 启发式论文条目抽取
- PDF 识别与下载
- 子页面抓取
- Bing 搜索回填接口
- 结果写盘与基础错误分类
- 单元测试、集成测试、mock E2E

## 已知限制

- 更适合静态 academic homepage；对重度 JS 渲染页面支持有限
- 论文条目抽取是启发式规则，可能会产生噪声条目
- 搜索回填依赖 `BING_SEARCH_API_KEY`
- 当前没有浏览器自动化，因此无法处理必须点击按钮后才出现内容的页面

## 测试

运行测试：

```bash
pytest -q
```

## 推送建议

仓库已经包含 `.gitignore`，默认会忽略本地下载结果、缓存和临时目录。首次 push 只需要提交这些核心内容：

```bash
git add .gitignore README.md pyproject.toml homepage2paper tests LICENSE
```

建议的首个提交信息：

```bash
git commit -m "Add homepage2paper CLI, crawler, parser, downloader, and tests"
```
