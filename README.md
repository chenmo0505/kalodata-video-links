# Kalodata 竞品视频链接采集 Skill

这是一个供 Codex 使用的 `kalodata-video-links` 技能包：在 Kalodata 商品详情页的「视频与广告」列表中读取带货视频数据，获取 TikTok 视频前端链接，并导出按产品分组的 XLSX 与 CSV。

## 先说明：这不是独立爬虫程序

本包核心是 `SKILL.md` 中的 Codex 工作流说明。上次任务确实使用了这个 `kalodata-video-links` skill，并按要求使用已打开的 ego 页面；同时遵循 ego-browser 的浏览器操作指南。实际采集时的逐轮浏览器脚本是该次会话的临时脚本，**没有作为一套通用采集器包含在本 GitHub 包中**。本包提供记录导出器及 Chrome/CDP 启动辅助脚本，不提供可脱离 Codex 和已登录浏览器独立运行的 Kalodata 爬虫。

## 文件

- `SKILL.md`：Codex 技能指令、浏览器选择、采集流程、断点和安全规则。
- `config/browsers.json`：可编辑的浏览器及默认参数示例；先替换本机路径再使用。
- `scripts/export_results.py`：把 JSONL 采集记录去重并导出 XLSX/CSV。
- `scripts/start-browser.ps1`：仅供配置为 `cdp` 的浏览器后端启动/复用 Chrome。
- `requirements.txt`：Excel 导出依赖。

## 安装给 Codex

将整个 `kalodata-video-links` 目录放入 Codex 的 skills 目录，例如 Windows：

```text
%USERPROFILE%\.codex\skills\kalodata-video-links\
```

确认 `SKILL.md` 位于该目录根部。若你使用的是其他 Codex 环境，应放入该环境配置的 skills 目录。重启/刷新 Codex 后，提交任务时可以直接提到 `$kalodata-video-links`；也可以用自然语言说明需求，让 Codex 按技能描述选择它。

## 使用方法

在 Codex 中提供 Kalodata 商品详情链接和下列任务参数，例如：

```text
使用 kalodata-video-links：
站点：VN
产品名：纯黑TPU
颜色：黑色（若我要求全部采集，则不按颜色筛除）
采集页码：第7页至第18页
浏览器：ego（使用我已经打开并登录的 Kalodata 页面）
```

技能将按以下流程执行：

1. 读取 `config/browsers.json` 并确定浏览器。用户指定浏览器优先于默认设置。
2. 从商品详情页核对商品标题、店铺名、站点、时间范围及视频列表。
3. 按要求的页码/数量逐页读取排名、文案、成交金额、观看次数、销量、发布日期及视频 ID/详情入口。
4. 通过页面可见信息获取 TikTok 前端链接；逐条写入 JSONL 断点文件，遇到登录、验证码或安全拦截时交给用户手动处理，不尝试绕过。
5. 采集结束后运行导出脚本，交付 XLSX 和 CSV，并说明缺链及原因。

如果要按颜色筛选，需在任务中讲清楚筛选标准。是否检查封面/视频画面，应依用户授权和实际素材核验需求决定；不要把未核验的颜色写成已确认。

## 浏览器配置

复制/编辑 `config/browsers.json`：

- `active`：`ego`、`chrome`、`builtin` 或 `auto`。
- `ego.script_dir`：存放每轮临时 `.mjs` 浏览器脚本的位置；需为本机可写目录。
- `chrome.exe`、`chrome.profile_dir`、`chrome.port`：仅 Chrome/CDP 后端所需。
- `output_dir`：采集记录和导出文件位置。

配置文件里的 `C:/Users/你的用户名/...` 是占位路径，使用前请替换。不要把 Cookie、浏览器用户数据目录、登录凭据或任何密钥提交到仓库。

使用 ego 时，需已安装并能运行 `ego-browser` CLI；技能会要求先读取该 CLI 当前版本的使用指南。使用 Chrome 时，需要本机 Chrome 及 `agent-browser` 工具。`start-browser.ps1` 仅启动/复用 Chrome CDP 后端；它不会登录 Kalodata。

## 导出 JSONL

采集后准备 UTF-8 编码的 `records.jsonl`，一行一条 JSON 对象，字段如下：

```json
{"product_name":"纯黑TPU","shop_name":"示例店铺","kalodata_title":"商品标题","kalodata_url":"https://www.kalodata.com/product/detail?id=...","rank":1,"caption":"视频文案","creator":"creator_name","publish_date":"2026/11/21","views":"1.2万","units_sold":"15","gmv":"₫1.23万","tiktok_url":"https://www.tiktok.com/@creator_name/video/1234567890","note":""}
```

安装依赖并运行：

```powershell
python -m pip install -r requirements.txt
python scripts/export_results.py --input .\\records.jsonl --output-dir .\\outputs --name VN纯黑TPU
```

脚本按 TikTok 视频 ID 去重，同一视频没有有效 TikTok ID 时按产品名和排名去重；生成汇总工作表、每个产品单独工作表及同名 CSV。XLSX 中有效 TikTok 链接可点击。

## 数据与安全边界

- 仅读取用户已登录页面展示的数据；不重放 Kalodata 内部 API。
- 不导出 Cookie、令牌或密码；不下载视频；不点赞、关注、评论或转发。
- 登录、验证码及安全验证由用户本人处理。不要自动化绕过验证。
- 页面没有显示的数据留空并注明，不推测补造。
- 页面数据、TikTok 链接及视频可播放性是不同验证层级；未验证的内容应如实备注。
