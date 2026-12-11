#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
静态站本地预览：模拟 Cloudflare Pages 的“干净 URL”规则（/activities -> activities.html）。
用法： python preview.py [端口]
"""

import os
import sys
import http.server

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(BASE_DIR, "dist")


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=ROOT, **kwargs)

    def send_head(self):
        raw = self.path.split("?")[0].split("#")[0]
        target = self.translate_path(raw)
        if not os.path.exists(target):
            if os.path.exists(target + ".html"):
                self.path = raw + ".html"
            elif os.path.exists(os.path.join(target, "index.html")):
                self.path = raw.rstrip("/") + "/index.html"
            elif os.path.exists(os.path.join(ROOT, "404.html")):
                self.path = "/404.html"
                self.send_response(404)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                body = open(os.path.join(ROOT, "404.html"), "rb").read()
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                return self.wfile.write(body) or self.wfile
        return super().send_head()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    if not os.path.isdir(ROOT):
        sys.exit("没有 dist/ 目录，先运行 python export_static.py")
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), Handler) as httpd:
        print("静态预览： http://127.0.0.1:%d" % port)
        httpd.serve_forever()
