# everytools

在 Windows 上用 Python 查询 [Everything](https://www.voidtools.com/zh-cn/downloads/) 的本机索引。请先启动 Everything，等待索引加载。包内包含 32 位和 64 位 SDK DLL，默认按 **Python 进程位数** 选择。运行时只依赖标准库。

```shell
pip install everytools
```

当前版本为 **0.2.3**，重点优化查询性能、减少代码冗余，并保留 `EveryTools`、`Search`、`SearchBuilder` 和 `everytools.core` 的兼容接口。在本仓库进行开发或试用时，运行 `python -m pip install -e .`。

## 取前十个结果

```python
from everytools import SearchBuilder, FileFilter, SortType

rows = (
    SearchBuilder()
    .keywords("report")
    .filter(FileFilter().with_extensions("pdf", "docx"))
    .sort_by(SortType.DATE_MODIFIED_DESCENDING)
    .limit(10)
    .execute()
    .get_results()
)

print(len(rows), rows.total_results)  # 本次可见条数和全部命中数
for row in rows:
    print(row.full_path, row.size, row.date_modified)
```

对命中很多的查询，尽量在 `execute()` 前传 `limit(n)` 或 `max_results=n`。上限会传给 SDK。切片 `rows[:10]` 也可用，但不能减少已执行的首批查询。具体测量、复现命令和边界条件见[验证报告](PROJECT_EVALUATION_REPORT.md)。

## 已有查询字符串

```python
from everytools import Search, RequestFlag

search = Search("ext:py", max_results=20, request_flags=RequestFlag.FILE_NAME | RequestFlag.PATH)
search.execute()
rows = search.get_results()
print([row.full_path for row in rows[:5]])
```

- `Search.execute()` 返回 `None`。`SearchBuilder.execute()` 返回已经执行的 `Search`。需要刷新时再次执行即可。每次执行都会清除旧缓存。
- `Search` 支持 `match_case`、`match_path`、`match_whole_word`、`regex`、`sort_type`、`max_results` 和 `request_flags`。构建器对应方法为 `match_case()`、`match_path()`、`match_whole_word()`、`use_regex()`、`sort_by()`、`limit()` 和 `request_flags()`。
- `async_query=True` 延续 0.2.2 的同步行为。`execute()` 等待首批结果，`wait_for_completion(timeout_ms=...)` 无法中断正在运行的 SDK 调用。需要保持界面响应时，可在工作线程中调用查询。
- `max_results=None` 遍历所有命中，`0` 仅查询总数，负数抛出 `ValueError`。`rows.total_files` 和 `rows.total_folders` 首次访问时共用一次按类别计数的查询。需要这两个数时应考虑索引可能已刷新。
- 结果集支持重复遍历、整数索引、负索引、切片、`len(rows)` 和 `rows.to_list()`。`to_list()` 返回字典列表。读取大量数据时直接迭代，避免一次性创建列表。
- 默认请求文件名、目录、完整路径、扩展名、字节数、创建日期和修改日期。`FileResult` 提供 `name`、`path`、`full_path`、`extension`、`size`、`date_created`、`date_modified`、`date_accessed`、`date_run`、`attributes`、`run_count`、`highlighted_name`、`highlighted_path`、`is_file`、`is_folder`、`is_volume` 和 `to_dict()`。时间使用本地 `datetime`。未请求的可选元数据及获取失败的大小、日期用 `None` 表示，零字节文件保留 `0`。只请求名称和目录时仍会组合完整路径。

## 保留旧调用

```python
from everytools import EveryTools, SortType

et = EveryTools()
et.search_ext(ext="py", keywords="test")
print(et.get_search_keyword(), et.get_num_total_results())
print(et.get_num_total_file(), et.get_num_total_folder())
for item in et.results(max_num=5, sort_type=SortType.SIZE_DESCENDING):
    print(item["path"], item["name"], item["file_extension"], item["size"], item["modified_date"])
```

`search(keywords, math_path=False, math_case=False, whole_world=False, regex=False)` 保留历史参数名。`search_audio`、`search_zip`、`search_doc`、`search_exe`、`search_folder`、`search_pic`、`search_video` 接受可选关键词。`search_in_located(path, keywords="")` 直接拼接 Everything 表达式，带空格的路径需要自行加引号。

`results()` 返回字典迭代器，空结果可直接转成 `[]`。其余键为 `created_date`、`is_file`、`is_folder`、`is_volume`。日期为本地时间字符串或 `None`。为兼容旧行为，`max_num=0` 和 `max_num=None` 均表示不限条数。只需要命中数时，调用 `search()` 后直接读取计数即可。

## 过滤器与排序

```python
from everytools import DateFilter, DocumentFilter, FileFilter, FolderFilter, MediaFilter, SizeFilter

documents = DocumentFilter("office")
videos = MediaFilter("video").with_size_range(min_size=50 * 1024**2)
text = FileFilter().with_extensions(".md", "txt").with_content("TODO")
duplicates = FileFilter().duplicates_only()
empty = FolderFilter().empty_only()
folders = FolderFilter().with_items_count(2, 10)
recent = DateFilter.today().by_created_date()
period = DateFilter().by_modified_date().in_range("2025-01-01", "2025-12-31")
large = SizeFilter().larger_than_mb(10).smaller_than_gb(1)
```

把过滤器传入 `SearchBuilder().filter(...)`。`keywords(...)` 接受原始 [Everything 语法](https://www.voidtools.com/support/everything/searching/)，如 `*.txt`、`ext:py test`、`dm:today`、`file: !*.tmp`。过滤器与关键词都可多次添加。按名称重复不能判断两个文件内容相同。

| 类型 | 支持的值或方法 |
| --- | --- |
| `MediaFilter` | `audio`、`image`、`video`、`all` |
| `DocumentFilter` | `office`、`pdf`、`text`、`all` |
| `SizeFilter` | `larger_than`、`smaller_than`、`between` 采用字节，MB 和 GB 便捷方法采用 1024 进制 |
| `DateFilter` | `today`、`yesterday`、`this_week`、`last_week`，默认修改日期，可切换创建或访问日期。支持 `created_after`、`modified_after`、`after`、`before` 和 `in_range` |
| `SortType` | 26 个排序值，含名称、目录、大小、扩展名、日期等的升降序，详见 [constants.py](everytools/constants.py) |

## 运行与排错

```python
from everytools import EverythingError, SearchBuilder
from everytools.core import get_dll_loader

try:
    loader = get_dll_loader()
    print(loader.version, loader.is_db_loaded(), loader.is_admin())
    print(SearchBuilder().keywords("test").limit(1).execute().get_results().to_list())
except EverythingError as exc:
    print(exc)
```

- 没有命中时先检查索引范围和查询表达式。连接失败会抛出 `EverythingError` 的子类。DLL 缺失时会尝试从 voidtools 下载 SDK，也可调用 `everytools.utils.download.download_sdk_dll(dll_dir)`。
- 多个高层搜索共用进程内的 SDK 锁。每次执行复制首批，最多 4,096 条，后续分页重新查询。若遍历期间文件新增、删除或排序变化，跨页可能重复或遗漏。需要固定数据时，在索引稳定期间调用 `to_list()`。
- `everytools.core.get_api()` 提供底层 SDK 接口。多次调用组成一个事务时使用 `with everytools.core.SDK_LOCK:` 保护整个过程。直接操作 DLL 或在多个线程中修改同一搜索对象需由调用方协调。

三个[可运行示例](examples/README.md)分别展示快速入门、兼容接口和过滤组合。开发验证运行 `python -m pip install -r requirements-dev.txt` 和 `python -m pytest -q`。缺少 Windows 或本机索引时会跳过相应的集成测试。

## 版本记录

| 版本 | 更新 | 日期 |
| --- | --- | --- |
| 0.2.3 | 重构查询与 SDK 调用，支持 SDK 端结果限量和分页读取，优化结果获取及计数性能，精简代码并保持已有接口兼容 | 2026-12-20 |
| 0.2.2 | 修复新方法丢失文件大小和日期 | 2025-07-20 |
| 0.2.1 | 修复日期过滤器 | 2025-07-19 |
| 0.2.0 | 引入 Search、SearchBuilder 和过滤器 | 2025-07-19 |
| 0.0.1.4 | 移除 pandas 依赖 | 2025-07-06 |
| 0.0.1.2 | 修复扩展名搜索、结果扩展名和空结果 | 2021-10-06 |
| 0.0.1.1 | 修复安装依赖警告 | 2021-09-25 |
| 0.0.1.0 | 基础搜索与快捷方法 | 2021-09-25 |

作者 Jan Yang · yang.jiada@foxmail.com · [MIT](LICENSE)
