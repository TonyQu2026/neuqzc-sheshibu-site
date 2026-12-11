#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
静态导出：把 Flask 站整站渲染成纯静态目录 dist/，用于 Cloudflare Pages / GitHub Pages 部署。

用法：
    python export_static.py          # 导出到 dist/
导出后在本地也能预览： python -m http.server 8080 --directory dist
"""

import os
import re
import sys
import shutil
import sqlite3

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

import app as site  # noqa: E402

DIST = os.path.join(BASE_DIR, "dist")


def download_map():
    """材料 id -> 静态可访问地址（本地文件走 /static/uploads/，外部链接直接跳转）。"""
    con = sqlite3.connect(site.DB_PATH)
    con.row_factory = sqlite3.Row
    mapping = {}
    for row in con.execute("SELECT id, file_path, external_url FROM materials"):
        if row["file_path"]:
            mapping[row["id"]] = "/static/" + row["file_path"].replace("\\", "/")
        elif row["external_url"]:
            mapping[row["id"]] = row["external_url"]
    con.close()
    return mapping


def postprocess(html, dl):
    # 下载按钮：/download/3 -> 真实文件地址
    def repl(m):
        return 'href="%s"' % dl.get(int(m.group(1)), "#")
    html = re.sub(r'href="/download/(\d+)"', repl, html)
    # 兜底：残留的后台链接（正常已被 static_mode 隐藏）
    html = html.replace('href="/admin"', 'href="/"').replace('href="/admin/login"', 'href="/"')
    return html


def main():
    site.app.config["STATIC_MODE"] = True
    site.app.config["PER_PAGE"] = 10000
    client = site.app.test_client()

    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)

    dl = download_map()
    con = sqlite3.connect(site.DB_PATH)
    ids = [r[0] for r in con.execute("SELECT id FROM activities ORDER BY id")]
    con.close()

    pages = [
        ("/", "index.html"),
        ("/activities", "activities.html"),
        ("/news", "news.html"),
        ("/sanxia", "sanxia.html"),
        ("/archive", "archive.html"),
        ("/about", "about.html"),
    ]
    pages += [("/activities/%d" % i, "activities/%d.html" % i) for i in ids]

    written = 0
    for url, out in pages:
        resp = client.get(url)
        if resp.status_code != 200:
            print("跳过 %s（HTTP %s）" % (url, resp.status_code))
            continue
        path = os.path.join(DIST, out)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(postprocess(resp.get_data(as_text=True), dl))
        written += 1

    # 404 页
    resp = client.get("/__not_found__")
    with open(os.path.join(DIST, "404.html"), "w", encoding="utf-8") as f:
        f.write(postprocess(resp.get_data(as_text=True), dl))

    # activities 既是页面又是目录：补一份 index.html，
    # 这样 /activities 在 Cloudflare Pages 与本地预览下都不会落到目录列表
    shutil.copyfile(os.path.join(DIST, "activities.html"),
                    os.path.join(DIST, "activities", "index.html"))

    # 静态资源（css / js / uploads）
    shutil.copytree(os.path.join(BASE_DIR, "static"), os.path.join(DIST, "static"))

    total = 0
    for root, _, files in os.walk(DIST):
        for fn in files:
            total += os.path.getsize(os.path.join(root, fn))

    print("导出完成：%d 个页面 + 静态资源，共 %.1f MB" % (written + 1, total / 1024 / 1024))
    print("目录：%s" % DIST)
    print("本地预览：python -m http.server 8080 --directory dist")
    print("发布：npx wrangler pages deploy dist --project-name=neuqzc-sheshibu")


if __name__ == "__main__":
    main()
