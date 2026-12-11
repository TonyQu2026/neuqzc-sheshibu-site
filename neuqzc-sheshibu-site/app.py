#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
资源与材料学院 · 社会实践与志愿者部 官网
Flask + SQLite 单体应用：前台展示 + 后台管理（活动、公众号推文、材料归档、三下乡流程）
运行： python app.py
"""

import os
import json
import uuid
import sqlite3
import secrets
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect, url_for, session, flash,
    send_from_directory, abort, g
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
UPLOAD_DIR = os.path.join(BASE_DIR, "static", "uploads")
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")
DB_PATH = os.path.join(DATA_DIR, "site.db")

ALLOWED_EXT = {"pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "zip", "rar", "7z",
               "jpg", "jpeg", "png", "webp", "gif"}

CATEGORIES = ["志愿活动", "三下乡", "返家乡", "其他"]
MATERIAL_TYPES = ["通知文件", "申报模板", "结项材料", "新闻稿", "培训资料", "其他"]
STAGES = ["预答辩", "答辩", "结项"]

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 60 * 1024 * 1024  # 单次上传上限 60MB


# ---------------------------------------------------------------- 配置与数据库

def load_config():
    if not os.path.exists(CONFIG_PATH):
        cfg = {
            "secret_key": secrets.token_hex(32),
            "admin_user": "admin",
            "admin_password_hash": generate_password_hash("zyz2026"),
            "must_change_password": True,
            "site_name": "社会实践与志愿者部",
            "college": "资源与材料学院",
        }
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        return cfg
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(cfg):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


CFG = load_config()
app.secret_key = CFG["secret_key"]
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(UPLOAD_DIR, exist_ok=True)


@app.context_processor
def inject_static_mode():
    """静态导出时置 True，模板据此隐藏后台入口、启用纯前端筛选。"""
    return {"static_mode": bool(app.config.get("STATIC_MODE", False))}


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT '志愿活动',
    act_date TEXT,
    location TEXT,
    participants INTEGER DEFAULT 0,
    service_hours REAL DEFAULT 0,
    summary TEXT,
    content TEXT,
    cover TEXT,
    is_sample INTEGER DEFAULT 0,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS articles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    account TEXT,
    url TEXT NOT NULL,
    published_at TEXT,
    note TEXT,
    is_sample INTEGER DEFAULT 0,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS materials (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    mtype TEXT NOT NULL DEFAULT '通知文件',
    year INTEGER,
    term TEXT DEFAULT '学期',
    file_path TEXT,
    external_url TEXT,
    note TEXT,
    is_sample INTEGER DEFAULT 0,
    created_at TEXT
);
CREATE TABLE IF NOT EXISTS timeline (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    stage TEXT NOT NULL,
    title TEXT NOT NULL,
    timing TEXT,
    description TEXT,
    sort INTEGER DEFAULT 0
);
"""


SAMPLES = [
    ("示例·校园落叶清扫志愿服务", "志愿活动", "2026-11-08", "校园主干道", 42, 3,
     "秋季落叶集中期，组织志愿者分片清扫，保障通行安全。",
     "按路段分为四组，配备扫帚、编织袋与手套，清扫后统一清运。活动同步记录了服务时长，用于志愿者时长认定。"),
    ("示例·社区助老“一对一”陪伴", "志愿活动", "2026-10-19", "海港区某社区", 28, 4,
     "与社区对接，为独居老人提供陪伴、代购与简单家务帮助。",
     "两人一组入户，重点做聊天陪伴与生活协助，出发前完成服务规范与沟通话术培训。"),
    ("示例·图书馆图书整理", "志愿活动", "2026-09-27", "校图书馆", 36, 3,
     "协助图书馆完成书架整理与图书上架。",
     "按索书号归位，志愿者分三层同时作业，馆员现场指导。"),
    ("示例·寒假“返家乡”社会实践", "返家乡", "2026-02-10", "浙江绍兴", 15, 40,
     "返家乡开展基层治理观察与志愿服务，形成调研报告。",
     "以生源地为单位组队，围绕基层治理、环境整治开展走访，返校后统一提交实践报告与影像材料。"),
    ("示例·暑期“三下乡”湿地调研", "三下乡", "2026-07-15", "秦皇岛北戴河", 12, 80,
     "围绕滨海湿地生态状况开展实地调研与科普宣传。",
     "团队完成样点采样、访谈与科普宣讲，形成调研报告一份、科普推文两篇，作为结项支撑材料。"),
    ("示例·防艾宣传进宿舍", "志愿活动", "2026-12-01", "学生公寓", 50, 2,
     "世界艾滋病日主题宣传，覆盖多个宿舍楼。",
     "发放宣传折页、开展知识问答，同步回收问卷用于效果评估。"),
]


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    cur = db.execute("SELECT COUNT(*) c FROM activities")
    if cur.fetchone()["c"] == 0:
        now = datetime.now().isoformat(timespec="seconds")
        for row in SAMPLES:
            db.execute(
                "INSERT INTO activities (title,category,act_date,location,participants,service_hours,"
                "summary,content,is_sample,created_at) VALUES (?,?,?,?,?,?,?,?,1,?)",
                row + (now,),
            )
        db.commit()
    cur = db.execute("SELECT COUNT(*) c FROM timeline")
    if cur.fetchone()["c"] == 0:
        rows = [
            ("预答辩", "材料初审与选题把关", "每年 5 月中下旬",
             "提交项目申报书、团队信息与初步方案；部门组织预答辩，重点看选题价值、可行性与安全预案。", 1),
            ("预答辩", "方案修改与二次反馈", "预答辩后 1 周内",
             "按评委意见修改方案，补齐调研对象、行程安排与经费预算，形成定稿。", 2),
            ("答辩", "院级立项答辩", "每年 6 月上旬",
             "5—8 分钟汇报加评委提问，重点讲清“做什么、为什么是我们、怎么做、做成什么样”。", 3),
            ("答辩", "校级推荐与立项公示", "6 月中下旬",
             "按院级排序推荐校级团队，公示立项名单并完成保险、介绍信等出行手续。", 4),
            ("结项", "过程材料归集", "实践期间每周",
             "按周提交图文日志、影像素材与安全报备，作为结项与评优的过程依据。", 5),
            ("结项", "结项材料提交与评审", "开学后 2 周内",
             "提交结项报告、成果附件、经费决算与宣传成果；部门统一归档并组织结项评审。", 6),
        ]
        db.executemany(
            "INSERT INTO timeline (stage,title,timing,description,sort) VALUES (?,?,?,?,?)", rows)
        db.commit()
    db.close()


init_db()


# ---------------------------------------------------------------- 小工具

def is_admin():
    return session.get("admin") is True


def login_required(fn):
    from functools import wraps

    @wraps(fn)
    def wrapper(*a, **kw):
        if not is_admin():
            return redirect(url_for("admin_login", next=request.path))
        return fn(*a, **kw)

    return wrapper


def save_upload(file_storage):
    """保存上传文件，返回相对 static 的路径；无文件返回 None。"""
    if not file_storage or not file_storage.filename:
        return None
    name = secure_filename(file_storage.filename)
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in ALLOWED_EXT:
        return None
    fname = f"{uuid.uuid4().hex}.{ext}"
    file_storage.save(os.path.join(UPLOAD_DIR, fname))
    return f"uploads/{fname}"


def fmt_date(value):
    if not value:
        return ""
    try:
        d = datetime.strptime(value[:10], "%Y-%m-%d")
        return f"{d.year} 年 {d.month} 月 {d.day} 日"
    except ValueError:
        return value


app.jinja_env.filters["cn_date"] = fmt_date


@app.context_processor
def inject_globals():
    return {
        "site_name": CFG.get("site_name", "社会实践与志愿者部"),
        "college": CFG.get("college", "资源与材料学院"),
        "categories": CATEGORIES,
        "material_types": MATERIAL_TYPES,
        "stages": STAGES,
        "is_admin": is_admin(),
        "current_year": datetime.now().year,
    }


# ---------------------------------------------------------------- 前台

@app.route("/")
def index():
    db = get_db()
    stats = db.execute(
        "SELECT COUNT(*) n, COALESCE(SUM(participants),0) p, COALESCE(SUM(service_hours),0) h "
        "FROM activities"
    ).fetchone()
    volunteer_count = db.execute("SELECT COUNT(*) c FROM articles").fetchone()["c"]
    material_count = db.execute("SELECT COUNT(*) c FROM materials").fetchone()["c"]

    recent = db.execute(
        "SELECT * FROM activities ORDER BY COALESCE(act_date, created_at) DESC LIMIT 3"
    ).fetchall()
    articles = db.execute(
        "SELECT * FROM articles ORDER BY COALESCE(published_at, created_at) DESC LIMIT 4"
    ).fetchall()
    stages = db.execute("SELECT * FROM timeline ORDER BY sort LIMIT 6").fetchall()

    by_cat = db.execute(
        "SELECT category, COUNT(*) c FROM activities GROUP BY category ORDER BY c DESC"
    ).fetchall()
    total_cat = sum(r["c"] for r in by_cat) or 1

    return render_template(
        "index.html", stats=stats, recent=recent, articles=articles, stages=stages,
        by_cat=by_cat, total_cat=total_cat, material_count=material_count,
        article_count=volunteer_count,
    )


@app.route("/activities")
def activities():
    db = get_db()
    cat = request.args.get("cat", "").strip()
    year = request.args.get("year", "").strip()
    q = request.args.get("q", "").strip()
    page = max(1, int(request.args.get("page", 1) or 1))
    per = app.config.get("PER_PAGE", 9)

    where, params = [], []
    if cat:
        where.append("category = ?")
        params.append(cat)
    if year:
        where.append("substr(act_date,1,4) = ?")
        params.append(year)
    if q:
        where.append("(title LIKE ? OR summary LIKE ? OR location LIKE ?)")
        params += [f"%{q}%"] * 3
    clause = ("WHERE " + " AND ".join(where)) if where else ""

    total = db.execute(f"SELECT COUNT(*) c FROM activities {clause}", params).fetchone()["c"]
    rows = db.execute(
        f"SELECT * FROM activities {clause} ORDER BY COALESCE(act_date, created_at) DESC "
        f"LIMIT ? OFFSET ?", params + [per, (page - 1) * per]
    ).fetchall()
    years = [r["y"] for r in db.execute(
        "SELECT DISTINCT substr(act_date,1,4) y FROM activities WHERE act_date IS NOT NULL "
        "ORDER BY y DESC").fetchall()]

    return render_template(
        "activities.html", rows=rows, cat=cat, year=year, q=q, page=page,
        pages=max(1, (total + per - 1) // per), total=total, years=years,
    )


@app.route("/activities/<int:aid>")
def activity_detail(aid):
    db = get_db()
    row = db.execute("SELECT * FROM activities WHERE id = ?", (aid,)).fetchone()
    if not row:
        abort(404)
    related = db.execute(
        "SELECT * FROM activities WHERE category = ? AND id != ? "
        "ORDER BY COALESCE(act_date, created_at) DESC LIMIT 3", (row["category"], aid)
    ).fetchall()
    return render_template("activity.html", a=row, related=related)


@app.route("/news")
def news():
    db = get_db()
    q = request.args.get("q", "").strip()
    params = []
    clause = ""
    if q:
        clause = "WHERE title LIKE ? OR note LIKE ? OR account LIKE ?"
        params = [f"%{q}%"] * 3
    rows = db.execute(
        f"SELECT * FROM articles {clause} ORDER BY COALESCE(published_at, created_at) DESC", params
    ).fetchall()
    return render_template("news.html", rows=rows, q=q)


@app.route("/sanxia")
def sanxia():
    db = get_db()
    stages_rows = db.execute("SELECT * FROM timeline ORDER BY sort").fetchall()
    grouped = {s: [r for r in stages_rows if r["stage"] == s] for s in STAGES}
    mats = db.execute(
        "SELECT * FROM materials WHERE mtype IN ('申报模板','结项材料','培训资料') "
        "ORDER BY year DESC, created_at DESC LIMIT 8"
    ).fetchall()
    acts = db.execute(
        "SELECT * FROM activities WHERE category IN ('三下乡','返家乡') "
        "ORDER BY COALESCE(act_date, created_at) DESC LIMIT 4"
    ).fetchall()
    return render_template("sanxia.html", grouped=grouped, mats=mats, acts=acts)


@app.route("/archive")
def archive():
    db = get_db()
    mtype = request.args.get("type", "").strip()
    year = request.args.get("year", "").strip()
    where, params = [], []
    if mtype:
        where.append("mtype = ?")
        params.append(mtype)
    if year:
        where.append("year = ?")
        params.append(year)
    clause = ("WHERE " + " AND ".join(where)) if where else ""
    rows = db.execute(
        f"SELECT * FROM materials {clause} ORDER BY year DESC, created_at DESC", params
    ).fetchall()
    years = [r["y"] for r in db.execute(
        "SELECT DISTINCT year y FROM materials WHERE year IS NOT NULL ORDER BY y DESC").fetchall()]
    return render_template("archive.html", rows=rows, mtype=mtype, year=year, years=years)


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(UPLOAD_DIR, filename, as_attachment=False)


@app.route("/download/<int:mid>")
def download(mid):
    db = get_db()
    row = db.execute("SELECT * FROM materials WHERE id = ?", (mid,)).fetchone()
    if not row:
        abort(404)
    if row["file_path"]:
        return send_from_directory(
            os.path.join(BASE_DIR, "static"), row["file_path"], as_attachment=True,
            download_name=row["title"] + os.path.splitext(row["file_path"])[1]
        )
    if row["external_url"]:
        return redirect(row["external_url"])
    abort(404)


# ---------------------------------------------------------------- 后台

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        user = request.form.get("user", "").strip()
        pwd = request.form.get("password", "")
        cfg = load_config()
        if user == cfg["admin_user"] and check_password_hash(cfg["admin_password_hash"], pwd):
            session["admin"] = True
            flash("登录成功，建议先在“账号设置”里改掉初始密码。", "ok")
            return redirect(request.args.get("next") or url_for("admin_dashboard"))
        flash("账号或密码不正确。", "err")
    return render_template("admin_login.html")


@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/admin")
@login_required
def admin_dashboard():
    db = get_db()
    counts = {
        "activities": db.execute("SELECT COUNT(*) c FROM activities").fetchone()["c"],
        "articles": db.execute("SELECT COUNT(*) c FROM articles").fetchone()["c"],
        "materials": db.execute("SELECT COUNT(*) c FROM materials").fetchone()["c"],
        "timeline": db.execute("SELECT COUNT(*) c FROM timeline").fetchone()["c"],
    }
    recent = db.execute("SELECT * FROM activities ORDER BY id DESC LIMIT 5").fetchall()
    return render_template("admin/dashboard.html", counts=counts, recent=recent,
                           must_change=CFG.get("must_change_password"))


@app.route("/admin/activities")
@login_required
def admin_activities():
    db = get_db()
    rows = db.execute("SELECT * FROM activities ORDER BY COALESCE(act_date, created_at) DESC").fetchall()
    return render_template("admin/activities.html", rows=rows)


@app.route("/admin/activities/new", methods=["GET", "POST"])
@app.route("/admin/activities/<int:aid>/edit", methods=["GET", "POST"])
@login_required
def admin_activity_form(aid=None):
    db = get_db()
    row = db.execute("SELECT * FROM activities WHERE id = ?", (aid,)).fetchone() if aid else None
    if aid and not row:
        abort(404)
    data = dict(row) if row else {}
    if request.method == "POST":
        data = {**data, **request.form.to_dict()}
        cover = save_upload(request.files.get("cover")) or data.get("cover")
        vals = (
            (data.get("title") or "").strip(),
            data.get("category") or "志愿活动",
            data.get("act_date") or None,
            (data.get("location") or "").strip(),
            int(data.get("participants") or 0),
            float(data.get("service_hours") or 0),
            (data.get("summary") or "").strip(),
            (data.get("content") or "").strip(),
            cover,
        )
        if not vals[0]:
            flash("标题不能为空。", "err")
            return render_template("admin/activity_form.html", data=data, aid=aid)
        if aid:
            db.execute(
                "UPDATE activities SET title=?,category=?,act_date=?,location=?,participants=?,"
                "service_hours=?,summary=?,content=?,cover=? WHERE id=?",
                vals + (aid,))
        else:
            db.execute(
                "INSERT INTO activities (title,category,act_date,location,participants,service_hours,"
                "summary,content,cover,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                vals + (datetime.now().isoformat(timespec="seconds"),))
        db.commit()
        flash("已保存。", "ok")
        return redirect(url_for("admin_activities"))
    return render_template("admin/activity_form.html", data=data, aid=aid)


@app.route("/admin/activities/<int:aid>/delete", methods=["POST"])
@login_required
def admin_activity_delete(aid):
    db = get_db()
    db.execute("DELETE FROM activities WHERE id = ?", (aid,))
    db.commit()
    flash("已删除。", "ok")
    return redirect(url_for("admin_activities"))


@app.route("/admin/articles")
@login_required
def admin_articles():
    db = get_db()
    rows = db.execute("SELECT * FROM articles ORDER BY COALESCE(published_at, created_at) DESC").fetchall()
    return render_template("admin/articles.html", rows=rows)


@app.route("/admin/articles/new", methods=["GET", "POST"])
@app.route("/admin/articles/<int:aid>/edit", methods=["GET", "POST"])
@login_required
def admin_article_form(aid=None):
    db = get_db()
    row = db.execute("SELECT * FROM articles WHERE id = ?", (aid,)).fetchone() if aid else None
    if aid and not row:
        abort(404)
    data = dict(row) if row else {}
    if request.method == "POST":
        data = {**data, **request.form.to_dict()}
        url = (data.get("url") or "").strip()
        if not url.startswith("http"):
            flash("请填写完整的公众号文章链接（以 http 开头）。", "err")
            return render_template("admin/article_form.html", data=data, aid=aid)
        vals = (
            (data.get("title") or "").strip(),
            (data.get("account") or "").strip(),
            url,
            data.get("published_at") or None,
            (data.get("note") or "").strip(),
        )
        if aid:
            db.execute("UPDATE articles SET title=?,account=?,url=?,published_at=?,note=? WHERE id=?",
                       vals + (aid,))
        else:
            db.execute(
                "INSERT INTO articles (title,account,url,published_at,note,created_at) "
                "VALUES (?,?,?,?,?,?)", vals + (datetime.now().isoformat(timespec="seconds"),))
        db.commit()
        flash("已保存。", "ok")
        return redirect(url_for("admin_articles"))
    return render_template("admin/article_form.html", data=data, aid=aid)


@app.route("/admin/articles/<int:aid>/delete", methods=["POST"])
@login_required
def admin_article_delete(aid):
    db = get_db()
    db.execute("DELETE FROM articles WHERE id = ?", (aid,))
    db.commit()
    flash("已删除。", "ok")
    return redirect(url_for("admin_articles"))


@app.route("/admin/materials")
@login_required
def admin_materials():
    db = get_db()
    rows = db.execute("SELECT * FROM materials ORDER BY year DESC, created_at DESC").fetchall()
    return render_template("admin/materials.html", rows=rows)


@app.route("/admin/materials/new", methods=["GET", "POST"])
@app.route("/admin/materials/<int:mid>/edit", methods=["GET", "POST"])
@login_required
def admin_material_form(mid=None):
    db = get_db()
    row = db.execute("SELECT * FROM materials WHERE id = ?", (mid,)).fetchone() if mid else None
    if mid and not row:
        abort(404)
    data = dict(row) if row else {}
    if request.method == "POST":
        data = {**data, **request.form.to_dict()}
        uploaded = save_upload(request.files.get("file"))
        file_path = uploaded or data.get("file_path")
        vals = (
            (data.get("title") or "").strip(),
            data.get("mtype") or "通知文件",
            int(data.get("year") or 0) or None,
            data.get("term") or "学期",
            file_path,
            (data.get("external_url") or "").strip() or None,
            (data.get("note") or "").strip(),
        )
        if not vals[0]:
            flash("材料名称不能为空。", "err")
            return render_template("admin/material_form.html", data=data, mid=mid)
        if mid:
            db.execute("UPDATE materials SET title=?,mtype=?,year=?,term=?,file_path=?,"
                       "external_url=?,note=? WHERE id=?", vals + (mid,))
        else:
            db.execute("INSERT INTO materials (title,mtype,year,term,file_path,external_url,note,"
                       "created_at) VALUES (?,?,?,?,?,?,?,?)",
                       vals + (datetime.now().isoformat(timespec="seconds"),))
        db.commit()
        flash("已保存。", "ok")
        return redirect(url_for("admin_materials"))
    return render_template("admin/material_form.html", data=data, mid=mid)


@app.route("/admin/materials/<int:mid>/delete", methods=["POST"])
@login_required
def admin_material_delete(mid):
    db = get_db()
    db.execute("DELETE FROM materials WHERE id = ?", (mid,))
    db.commit()
    flash("已删除。", "ok")
    return redirect(url_for("admin_materials"))


@app.route("/admin/timeline", methods=["GET", "POST"])
@login_required
def admin_timeline():
    db = get_db()
    if request.method == "POST":
        db.execute(
            "INSERT INTO timeline (stage,title,timing,description,sort) VALUES (?,?,?,?,?)",
            (request.form.get("stage", "预答辩"), request.form.get("title", "").strip(),
             request.form.get("timing", "").strip(), request.form.get("description", "").strip(),
             int(request.form.get("sort") or 0)))
        db.commit()
        flash("已新增流程节点。", "ok")
        return redirect(url_for("admin_timeline"))
    rows = db.execute("SELECT * FROM timeline ORDER BY sort, id").fetchall()
    return render_template("admin/timeline.html", rows=rows)


@app.route("/admin/timeline/<int:tid>/delete", methods=["POST"])
@login_required
def admin_timeline_delete(tid):
    db = get_db()
    db.execute("DELETE FROM timeline WHERE id = ?", (tid,))
    db.commit()
    flash("已删除。", "ok")
    return redirect(url_for("admin_timeline"))


@app.route("/admin/settings", methods=["GET", "POST"])
@login_required
def admin_settings():
    cfg = load_config()
    if request.method == "POST":
        new_pwd = request.form.get("new_password", "")
        confirm = request.form.get("confirm_password", "")
        if new_pwd:
            if len(new_pwd) < 6:
                flash("密码至少 6 位。", "err")
            elif new_pwd != confirm:
                flash("两次输入的密码不一致。", "err")
            else:
                cfg["admin_password_hash"] = generate_password_hash(new_pwd)
                cfg["must_change_password"] = False
                save_config(cfg)
                globals()["CFG"] = cfg
                flash("密码已更新。", "ok")
                return redirect(url_for("admin_settings"))
        site = request.form.get("site_name", "").strip()
        college = request.form.get("college", "").strip()
        if site or college:
            cfg["site_name"] = site or cfg["site_name"]
            cfg["college"] = college or cfg["college"]
            save_config(cfg)
            globals()["CFG"] = cfg
            flash("站点信息已更新。", "ok")
            return redirect(url_for("admin_settings"))
    return render_template("admin/settings.html", cfg=cfg)


@app.route("/admin/samples/clear", methods=["POST"])
@login_required
def admin_clear_samples():
    db = get_db()
    db.execute("DELETE FROM activities WHERE is_sample = 1")
    db.execute("DELETE FROM materials WHERE is_sample = 1")
    db.commit()
    flash("示例数据已清空，可以开始录入真实内容了。", "ok")
    return redirect(url_for("admin_dashboard"))


@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


if __name__ == "__main__":
    print("=" * 60)
    print("  社会实践与志愿者部 站点已启动")
    print("  前台  http://127.0.0.1:5000")
    print("  后台  http://127.0.0.1:5000/admin  （初始账号 admin / zyz2026）")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, debug=False)
