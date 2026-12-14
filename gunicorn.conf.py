"""Gunicorn settings, picked up automatically from the working directory.

Without this file gunicorn runs one sync worker: one request at a time. A story
renders in ~15 ms, but when Googlebot crawls a burst of pages they queue behind
each other, waits climb past 15 s, and Search Console logs them as server
errors (5xx), which in turn makes Google crawl the rest of the site slower.

Two processes x four threads serve eight requests at once for little extra
memory. The in-process scheduler is safe with several workers (it takes a
Postgres advisory lock, see src/scheduler.py).

Flags on the start command (for example `-w 1`) override these values.

NOTE: as of 2026-12-13 Render starts the site with `python src/main.py` (Flask's
own server), so this file is inert until the start command becomes
`gunicorn "src.main:create_app()"`.
"""
import os

bind = f"0.0.0.0:{os.environ.get('PORT', '10000')}"
workers = int(os.environ.get("WEB_CONCURRENCY", "2"))
worker_class = "gthread"
threads = int(os.environ.get("GUNICORN_THREADS", "4"))
timeout = 120          # a slow request should finish, not kill the worker mid-crawl
graceful_timeout = 30
keepalive = 5          # Cloudflare keeps connections to the origin open
max_requests = 2000    # recycle workers now and then so memory stays flat
max_requests_jitter = 200


def on_starting(server):
    server.log.info("gunicorn.conf.py: %s workers x %s threads, timeout %ss",
                    server.cfg.workers, server.cfg.threads, server.cfg.timeout)
