#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
WSGI 入口。用于 PythonAnywhere / gunicorn / uWSGI 等生产环境。
本地开发仍用 python app.py 即可。
"""

import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import app as application  # noqa: E402

# 兼容少数只认 "app" 名字的宿主
app = application

if __name__ == "__main__":
    application.run(host="0.0.0.0", port=5000)
