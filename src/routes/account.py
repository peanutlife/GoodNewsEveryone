"""Passwordless accounts: a sign-in link by email, a personal page, and sync for feelings and the journal.

No passwords to forget or leak. The link is signed with the app secret and lives 30 minutes.
"""
from __future__ import annotations

import logging
import os
import re
import secrets
from datetime import datetime, timedelta

from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from src.chapters import chapter_time, similar_stories
from src.models.article import FEELINGS, Article, Feeling, JournalEntry, Like, thread_root, thread_for
from src.models.subscriber import EmailSubscriber
from src.models.user import User, db

logger = logging.getLogger(__name__)
account_bp = Blueprint("account", __name__)

LINK_MAX_AGE = 30 * 60
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _serializer() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"], salt="peanut-signin")


def make_signin_token(email: str) -> str:
    return _serializer().dumps(email.strip().lower())


def read_signin_token(token: str) -> str | None:
    try:
        return _serializer().loads(token, max_age=LINK_MAX_AGE)
    except (BadSignature, SignatureExpired):
        return None


# Sign-in links go to any address typed in, so bots use the form to fire mail at strangers.
# Per-process limits (each gunicorn worker keeps its own): one link per address per 10 minutes,
# 5 per IP per hour, and a daily ceiling for the whole process.
_SENT_TO: dict[str, datetime] = {}
_SENT_FROM: dict[str, list[datetime]] = {}
_DAY_COUNT = {"day": None, "n": 0}
SIGNIN_DAILY_CAP = int(os.environ.get("PEANUT_SIGNIN_DAILY_CAP", "100"))


def _client_ip() -> str:
    fwd = request.headers.get("X-Forwarded-For", "")
    return (fwd.split(",")[0].strip() if fwd else request.remote_addr) or "?"


def _signin_allowed(email: str, ip: str) -> bool:
    now = datetime.utcnow()
    if _DAY_COUNT["day"] != now.date():
        _DAY_COUNT.update(day=now.date(), n=0)
        _SENT_TO.clear()
        _SENT_FROM.clear()
    if _DAY_COUNT["n"] >= SIGNIN_DAILY_CAP:
        return False
    last = _SENT_TO.get(email)
    if last and now - last < timedelta(minutes=10):
        return False
    recent = [t for t in _SENT_FROM.get(ip, []) if now - t < timedelta(hours=1)]
    if len(recent) >= 5:
        _SENT_FROM[ip] = recent
        return False
    recent.append(now)
    _SENT_FROM[ip] = recent
    _SENT_TO[email] = now
    _DAY_COUNT["n"] += 1
    return True


def _mail_ready() -> bool:
    return bool(os.environ.get("MAIL_USERNAME") and os.environ.get("MAIL_PASSWORD"))


def send_signin_link(email: str, link: str) -> bool:
    from src.config import config
    from src.email_service import EmailService
    env = os.environ.get("FLASK_ENV", "production")
    svc = EmailService(config.get(env, config["production"]))
    text = ("Here is your Peanutlife sign-in link. It works for 30 minutes and only once you open it:\n\n"
            f"{link}\n\nIf you did not ask for this, ignore this email. Nothing happens unless the link is opened.")
    html = (f"<div style='font-family:Nunito Sans,system-ui,sans-serif;font-size:16px;color:#1F2A24;max-width:520px'>"
            f"<p style='font-size:22px;font-weight:700;margin:0 0 12px'>Your sign-in link 🥜</p>"
            f"<p>Tap the button to sign in to Peanutlife. The link works for 30 minutes.</p>"
            f"<p style='margin:22px 0'><a href='{link}' style='background:#B2641A;color:#fff;padding:12px 20px;border-radius:999px;"
            f"text-decoration:none;font-weight:700'>Sign me in</a></p>"
            f"<p style='font-size:13px;color:#5B655E'>If you did not ask for this, ignore it. Nothing happens unless the link is opened.</p></div>")
    ok = svc.send_email(email, "Your Peanutlife sign-in link", html, text)
    if not ok:
        logger.warning("Sign-in mail failed for %s: %s", email, svc.last_error)
    return bool(ok)


def _get_or_create_user(email: str) -> User:
    user = User.query.filter(db.func.lower(User.email) == email).first()
    if user:
        return user
    base = re.sub(r"[^a-z0-9]+", "-", email.split("@")[0].lower()).strip("-") or "reader"
    username = base
    while User.query.filter_by(username=username).first():
        username = f"{base}-{secrets.token_hex(2)}"
    user = User(username=username, email=email)
    user.set_password(secrets.token_urlsafe(24))  # never used; the column is required by the legacy schema
    db.session.add(user)
    db.session.commit()
    return user


@account_bp.route("/signin", methods=["GET", "POST"])
def signin():
    if current_user.is_authenticated:
        return redirect(url_for("account.me"))
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        sent_page = render_template("site/message.html", title="Check your email 📬",
                                    body=f"We sent a sign-in link to {email}. It works for 30 minutes. You can close this tab.")
        if request.form.get("website"):  # bots fill in every field; people never see this one
            return sent_page
        if not _EMAIL_RE.match(email):
            flash("That doesn't look like an email address.", "danger")
            return redirect(url_for("account.signin"))
        if not _mail_ready():
            flash("Sign-in links aren't switched on yet. The mail server still needs to be set up.", "danger")
            return redirect(url_for("account.signin"))
        if not _signin_allowed(email, _client_ip()):
            logger.warning("Sign-in link refused by rate limit (ip %s)", _client_ip())
            return sent_page  # same page either way, so bots learn nothing
        link = url_for("account.signin_token", token=make_signin_token(email), _external=True)
        if send_signin_link(email, link):
            return sent_page
        flash("We couldn't send the email just now. Please try again in a few minutes.", "danger")
        return redirect(url_for("account.signin"))
    return render_template("site/signin.html")


@account_bp.route("/signin/<token>")
def signin_token(token: str):
    email = read_signin_token(token)
    if not email:
        return render_template("site/message.html", title="That link has expired",
                               body="Sign-in links work for 30 minutes. Ask for a fresh one and try again."), 400
    user = _get_or_create_user(email)
    login_user(user, remember=True, duration=timedelta(days=90))
    user.last_login = datetime.utcnow()
    vid = request.cookies.get("pv") or ""
    if vid:  # hearts tapped on this device before signing in now belong to the account
        Like.query.filter(Like.vid == vid, Like.user_id.is_(None)).update({Like.user_id: user.id})
    db.session.commit()
    flash("You're signed in. Your feelings and your journal now follow you between devices.", "success")
    return redirect(url_for("account.me"))


@account_bp.route("/signout")
def signout():
    logout_user()
    flash("Signed out. Your notes stay in your account for next time.", "info")
    return redirect(url_for("site.home"))


@account_bp.route("/me")
@login_required
def me():
    since = datetime.utcnow().date() - timedelta(days=29)
    feelings = {f.day: f.feeling for f in Feeling.query.filter(Feeling.user_id == current_user.id, Feeling.day >= since).all()}
    days = [since + timedelta(days=i) for i in range(30)]
    entries = (JournalEntry.query.filter_by(user_id=current_user.id).order_by(JournalEntry.day.desc()).limit(90).all())
    sub = EmailSubscriber.query.filter(db.func.lower(EmailSubscriber.email) == current_user.email.lower()).first()
    counts = {k: 0 for k in FEELINGS}
    for v in feelings.values():
        if v in counts:
            counts[v] += 1
    threads, for_you, fav, because = _followed_threads(), [], [], []
    if threads:
        members = [t["root"] for t in threads] + [c for t in threads for c in t["chapters"]]
        because = similar_stories([t["root"] for t in threads], {a.id for a in members})
        fav, for_you = _for_you(members, {a.id for _, sims in because for a in sims})
    fresh = [(t, c) for t in threads for c in t["chapters"] if c.id in t["new_ids"]]
    return render_template("site/me.html", days=days, feelings=feelings, entries=entries, counts=counts,
                           subscribed=bool(sub and sub.is_active), threads=threads, for_you=for_you, fav=fav,
                           because=because, fresh=fresh)


def _followed_threads() -> list[dict]:
    """Every story this reader hearted, grouped into threads, newest activity first. Marks chapters they haven't seen."""
    vid = request.cookies.get("pv") or ""
    likes = Like.query.filter(db.or_(Like.user_id == current_user.id, Like.vid == vid)).order_by(Like.created_at.desc()).all()
    now = datetime.utcnow()
    out: dict[str, dict] = {}
    for lk in likes:
        a = db.session.get(Article, lk.article_id)
        if not a:
            continue
        root = thread_root(a)
        if root.id in out:
            continue
        chapters = thread_for(root)[1:]
        since = lk.seen_at or lk.created_at or now
        new = [c for c in chapters if chapter_time(c) > since]
        out[root.id] = {"root": root, "liked": lk.created_at, "chapters": chapters, "new": len(new), "new_ids": {c.id for c in new},
                        "last": (chapters[-1].published if chapters else root.published) or now}
        lk.seen_at = now
    db.session.commit()
    return sorted(out.values(), key=lambda t: (t["new"], t["last"]), reverse=True)


def _for_you(liked: list[Article], also_seen: set[str] = frozenset()) -> tuple[list[tuple[str, int]], list[Article]]:
    """Sections this reader hearts most, and recent good stories from them they haven't seen."""
    counts: dict[str, int] = {}
    for a in liked:
        if a.section:
            counts[a.section] = counts.get(a.section, 0) + 1
    fav = sorted(counts.items(), key=lambda kv: -kv[1])[:3]
    if not fav:
        return [], []
    seen = {a.id for a in liked} | set(also_seen)
    since = datetime.utcnow() - timedelta(days=14)
    rows = (Article.query.filter(Article.is_good_news.is_(True), Article.section.in_([s for s, _ in fav]),
                                 Article.published >= since, Article.id.notin_(list(seen)))
            .order_by(Article.score.desc(), Article.published.desc()).limit(6).all())
    return fav, rows


@account_bp.route("/api/journal", methods=["GET", "POST"])
@login_required
def journal():
    if request.method == "GET":
        rows = JournalEntry.query.filter_by(user_id=current_user.id).order_by(JournalEntry.day.desc()).limit(365).all()
        return jsonify({"entries": [{"d": r.day.isoformat(), "t": r.text} for r in rows]})
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()[:2000]
    try:
        day = datetime.strptime(str(data.get("day", "")), "%Y-%m-%d").date()
    except ValueError:
        day = datetime.utcnow().date()
    if not text:
        return jsonify({"error": "empty"}), 400
    row = JournalEntry.query.filter_by(user_id=current_user.id, day=day).first()
    if row:
        row.text, row.at = text, datetime.utcnow()
    else:
        db.session.add(JournalEntry(user_id=current_user.id, day=day, text=text))
    db.session.commit()
    return jsonify({"ok": True})
