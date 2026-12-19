"""把采集记录 (JSONL) 去重并导出为 xlsx（汇总表 + 每个产品一张表），同时输出同名 csv 备份。

用法:
  python export_results.py --input records.jsonl --output-dir <目录> [--name 批次名]

每行 JSONL 字段: product_name, shop_name, kalodata_title, kalodata_url, rank,
caption, creator, publish_date, views, units_sold, gmv, tiktok_url, note
"""
import argparse
import csv
import datetime
import json
import re
from collections import OrderedDict
from pathlib import Path

COLS = [("rank", "排名", 6), ("caption", "视频文案", 50), ("creator", "达人账号", 20),
        ("publish_date", "发布日期", 12), ("views", "观看次数", 12), ("units_sold", "销量", 9),
        ("gmv", "成交金额", 13), ("tiktok_url", "TikTok视频链接", 60), ("note", "备注", 24)]
SUM_COLS = [("product_name", "产品名", 18), ("shop_name", "店铺名", 18)] + COLS
VIDEO_RE = re.compile(r"tiktok\.com/@([^/?#]+)/video/(\d+)")


def load(path):
    recs, seen = [], set()
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            print(f"跳过第 {n} 行：不是合法 JSON")
            continue
        m = VIDEO_RE.search(r.get("tiktok_url") or "")
        if m:
            r["tiktok_url"] = f"https://www.tiktok.com/@{m.group(1)}/video/{m.group(2)}"
        key = (r.get("product_name"), m.group(2) if m else f"rank{r.get('rank')}")
        if key in seen:
            continue
        seen.add(key)
        try:
            r["rank"] = int(r.get("rank"))
        except (TypeError, ValueError):
            pass
        recs.append(r)
    groups = OrderedDict()
    for r in recs:
        groups.setdefault(r.get("product_name") or "未命名产品", []).append(r)
    for g in groups.values():
        g.sort(key=lambda r: r["rank"] if isinstance(r.get("rank"), int) else 10**9)
    return recs, groups


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow([c[1] for c in SUM_COLS])
        for r in rows:
            w.writerow([r.get(k, "") for k, _, _ in SUM_COLS])


def write_xlsx(path, groups):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    head = PatternFill("solid", fgColor="1F4E78")
    wrap = Alignment(wrap_text=True, vertical="top")

    def fill(ws, rows, cols, start):
        for i, (_, name, width) in enumerate(cols, 1):
            c = ws.cell(start, i, name)
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = head
            ws.column_dimensions[get_column_letter(i)].width = width
        for ri, r in enumerate(rows, start + 1):
            for ci, (k, _, _) in enumerate(cols, 1):
                c = ws.cell(ri, ci, r.get(k, ""))
                c.alignment = wrap
                if k == "tiktok_url" and r.get(k):
                    c.hyperlink = r[k]
                    c.font = Font(color="0563C1", underline="single")
        ws.freeze_panes = ws.cell(start + 1, 1)
        ws.auto_filter.ref = f"A{start}:{get_column_letter(len(cols))}{start + len(rows)}"

    wb = Workbook()
    ws = wb.active
    ws.title = "汇总"
    fill(ws, [r for g in groups.values() for r in g], SUM_COLS, 1)
    for name, rows in groups.items():
        ws = wb.create_sheet(re.sub(r"[\\/*?:\[\]]", "_", str(name))[:31])
        r0 = rows[0]
        ws.cell(1, 1, f"{name} ｜ 店铺：{r0.get('shop_name', '')} ｜ {r0.get('kalodata_title', '')}").font = Font(bold=True, size=12)
        ws.cell(2, 1, "Kalodata：").font = Font(bold=True)
        if r0.get("kalodata_url"):
            ws.cell(2, 2, r0["kalodata_url"]).hyperlink = r0["kalodata_url"]
        fill(ws, rows, COLS, 3)
    wb.save(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output-dir", required=True)
    ap.add_argument("--name", default="")
    a = ap.parse_args()
    out = Path(a.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    recs, groups = load(a.input)
    name = a.name or ("_".join(list(groups)[:2]) + ("等" if len(groups) > 2 else ""))
    name = re.sub(r'[\\/:*?"<>|]', "_", name) or "kalodata"
    stem = f"{name}_竞品视频_{datetime.date.today():%Y%m%d}"
    rows = [r for g in groups.values() for r in g]

    csv_path = out / f"{stem}.csv"
    write_csv(csv_path, rows)
    missing = sum(1 for r in rows if not r.get("tiktok_url"))
    print(f"共 {len(rows)} 条，{len(groups)} 个产品，无链接 {missing} 条")
    for g, rs in groups.items():
        print(f"  {g}｜店铺：{rs[0].get('shop_name', '')}｜{len(rs)} 条")
    print(f"CSV={csv_path}")
    try:
        xlsx_path = out / f"{stem}.xlsx"
        write_xlsx(xlsx_path, groups)
        print(f"XLSX={xlsx_path}")
    except ImportError:
        print("XLSX_FAILED=未找到 openpyxl，请交付 CSV 文件")
        sys.exit(1)


if __name__ == "__main__":
    main()

