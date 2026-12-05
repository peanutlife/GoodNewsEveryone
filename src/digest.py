"""The morning email: today's ten plus the daily letter, sent once a day per subscriber.

Replaces the legacy digest that read the old article cache. Content comes from the
published Edition rows, so the email always matches the front page.
"""
from __future__ import annotations

import html
from urllib.parse import quote
import logging
import os
from datetime import datetime

from src.models.user import db
from src.models.subscriber import EmailSubscriber
from src.models.article import SECTIONS, SECTION_META, log_event

logger = logging.getLogger("peanut.digest")

SITE = os.environ.get("PEANUT_SITE_URL", "https://www.peanutlife.com")
DIGEST_EDITION = os.environ.get("PEANUT_DIGEST_EDITION", "global")
DIGEST_HOUR = int(os.environ.get("PEANUT_DIGEST_HOUR", "12"))  # UTC; 12 = 8am New York, 9pm Tokyo

PAPER, INK, MUTED, ACCENT, LINE, CARD = "#FBF7F1", "#1F2A24", "#5C6660", "#B2641A", "#E8E1D5", "#FFFDF9"
DISPLAY = "'Fredoka','Trebuchet MS',Helvetica,Arial,sans-serif"
NIGHT, SUN = "#2B2F5A", "#F2C14E"


def subject_line(ed, picks: list) -> str:
    """Specific beats generic: the lead story is the subject. No exclamation marks or emoji (spam filters)."""
    lead = ((picks[0].enrichment or {}).get("headline") or picks[0].title) if picks else ""
    s = f"The world got a little better: {lead}" if lead else f"{len(picks)} good things for {ed.day.strftime('%A %-d %B')}"
    return s if len(s) <= 110 else s[:107].rsplit(" ", 1)[0] + "..."


def _esc(s: str | None) -> str:
    return html.escape(s or "", quote=True)


def build_html(ed, picks: list, unsubscribe_url: str) -> str:
    day = ed.day.strftime("%A %-d %B %Y")
    stories = []
    for i, a in enumerate(picks, 1):
        e = a.enrichment or {}
        headline = e.get("headline") or a.title
        why = e.get("why_card") or e.get("one_line") or ""
        action = e.get("action") or ""
        url = f"{SITE}/story/{a.slug}?utm_source=email"
        sans = "'Nunito Sans',Helvetica,Arial,sans-serif"
        why_html = (f'<p style="margin:0 0 8px 0;font:400 15px/1.55 {sans};color:{INK};">'
                    f'<span style="color:{ACCENT};font-weight:700;">Why it&#8217;s good news:</span> {_esc(why)}</p>') if why else ""
        action_html = (f'<p style="margin:0 0 8px 0;font:600 14px/1.5 {sans};color:{ACCENT};">Something you can do: '
                       f'<span style="font-weight:400;color:{INK};">{_esc(action)}</span></p>') if action else ""
        stories.append(f"""
<tr><td style="padding:0 0 18px 0;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{CARD};border:1px solid {LINE};border-radius:14px;">
    <tr><td style="padding:18px 20px;">
      <p style="margin:0 0 6px 0;font:600 12px/1.4 'Nunito Sans',Helvetica,Arial,sans-serif;color:{MUTED};letter-spacing:.02em;">
        <span style="color:{ACCENT};font-family:Georgia,serif;font-size:15px;font-weight:700;">{i}</span>&nbsp; {_esc(a.source_name)} · {_esc((SECTION_META.get(a.section) or {}).get('short', 'Today'))} · {a.read_minutes or 3} min
      </p>
      <h2 style="margin:0 0 8px 0;font:700 21px/1.25 {DISPLAY};color:{INK};">
        <a href="{url}" style="color:{INK};text-decoration:none;">{_esc(headline)}</a>
      </h2>
      {why_html}
      {action_html}
      <p style="margin:0;font:600 14px/1.4 'Nunito Sans',Helvetica,Arial,sans-serif;"><a href="{url}" style="color:{ACCENT};text-decoration:none;">Read the story &rarr;</a></p>
    </td></tr>
  </table>
</td></tr>""")

    letter = ""
    if ed.letter:
        sans = "'Nunito Sans',Helvetica,Arial,sans-serif"
        paras = "".join(f'<p style="margin:0 0 12px 0;font:400 16px/1.65 {sans};color:{INK};">{_esc(p.strip())}</p>'
                        for p in ed.letter.split("\n") if p.strip())
        letter = f"""
<tr><td style="padding:0 0 24px 0;">
  <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{CARD};border:1px solid {LINE};border-radius:14px;">
    <tr><td style="padding:22px 24px;">
      <p style="margin:0 0 4px 0;font:600 12px/1.4 'Nunito Sans',Helvetica,Arial,sans-serif;color:{MUTED};text-transform:uppercase;letter-spacing:.08em;">Today&#8217;s letter</p>
      <h2 style="margin:0 0 12px 0;font:700 22px/1.25 {DISPLAY};color:{INK};">{_esc(ed.letter_title or "Today's letter")}</h2>
      {paras}
    </td></tr>
  </table>
</td></tr>"""

    total_min = sum((a.read_minutes or 3) for a in picks)
    n = len(picks)
    wa = "https://wa.me/?text=" + html.escape(quote("Good news, every morning, no doom: " + SITE + "/?utm_source=whatsapp&utm_medium=email_forward"), quote=True)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light"><title>Good things for {_esc(day)}</title></head>
<body style="margin:0;padding:0;background:{PAPER};">
<span style="display:none;max-height:0;overflow:hidden;color:transparent;">Start your day with how the world is healing: {n} good things, about {total_min} minutes. &nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;</span>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{PAPER};">
<tr><td align="center" style="padding:28px 16px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;">
  <tr><td style="padding:0 0 18px 0;">
    <p style="margin:0 0 14px 0;font:700 19px/1.2 {DISPLAY};color:{INK};"><a href="{SITE}/?utm_source=email" style="color:{INK};text-decoration:none;">&#129372; Peanutlife</a></p>
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{NIGHT};border-radius:18px;">
      <tr><td style="padding:28px 26px 26px 26px;">
        <p style="margin:0 0 8px 0;font:600 13px/1.4 {DISPLAY};color:{SUN};letter-spacing:.04em;">GOOD MORNING &middot; {_esc(day.upper())}</p>
        <h1 style="margin:0 0 10px 0;font:700 29px/1.15 {DISPLAY};color:#FFFFFF;">Start your day with how the world is healing.</h1>
        <p style="margin:0 0 20px 0;font:400 15px/1.55 'Nunito Sans',Helvetica,Arial,sans-serif;color:#D9DCF0;">{n} good thing{'' if n == 1 else 's'} happened, about {total_min} minutes to read them all. Or take two minutes: let go of one worry, then see what went right.</p>
        <table role="presentation" cellpadding="0" cellspacing="0"><tr><td style="background:{SUN};border-radius:999px;">
          <a href="{SITE}/?utm_source=email&amp;utm_medium=ritual#ritual" style="display:inline-block;padding:13px 24px;font:700 16px/1 {DISPLAY};color:{INK};text-decoration:none;">&#127749; Take the 2-minute morning ritual</a>
        </td></tr></table>
      </td></tr>
    </table>
  </td></tr>
  {''.join(stories)}
  {letter}
  <tr><td style="padding:10px 0 0 0;">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{INK};border-radius:14px;">
      <tr><td style="padding:22px 24px;">
        <p style="margin:0 0 6px 0;font:700 20px/1.25 {DISPLAY};color:#FFFFFF;">That&#8217;s everything. You&#8217;re all caught up.</p>
        <p style="margin:0 0 16px 0;font:400 14px/1.5 'Nunito Sans',Helvetica,Arial,sans-serif;color:#D8DDD9;">Tomorrow&#8217;s good things arrive at the same time. Nothing else to scroll, on purpose. Go enjoy the day.</p>
        <p style="margin:0 0 10px 0;font:600 15px/1.45 {DISPLAY};color:{SUN};">Know someone who could use some good news today?</p>
        <table role="presentation" cellpadding="0" cellspacing="0"><tr>
          <td style="background:#DCF8C6;border-radius:999px;"><a href="{wa}" style="display:inline-block;padding:10px 18px;font:700 14px/1 {DISPLAY};color:{INK};text-decoration:none;">Send them Peanutlife on WhatsApp</a></td>
        </tr></table>
        <p style="margin:10px 0 0 0;font:400 13px/1.5 'Nunito Sans',Helvetica,Arial,sans-serif;color:#AEB7B1;">Or just forward this email. That works too.</p>
      </td></tr>
    </table>
  </td></tr>
  <tr><td style="padding:22px 4px 0 4px;">
    <p style="margin:0;font:400 12px/1.6 'Nunito Sans',Helvetica,Arial,sans-serif;color:{MUTED};">
      Liked one? Tap &#9829; on its page and we follow the story for you: next chapters and stories like it land on <a href="{SITE}/me" style="color:{MUTED};">your page</a>.<br>
      You asked for this email at peanutlife.com. One a day, no &#8220;we miss you&#8221; emails, and no tracking pixels: we genuinely don&#8217;t know whether you opened this, and we&#8217;re fine with that.<br>
      Summaries are written with AI from each publisher&#8217;s own reporting, and are not reviewed by a person before sending. The linked story is the source.<br>
      <a href="{unsubscribe_url}" style="color:{MUTED};">Unsubscribe in one tap</a> &nbsp;·&nbsp; <a href="{SITE}/about" style="color:{MUTED};">About</a> &nbsp;·&nbsp; <a href="{SITE}/promise" style="color:{MUTED};">Our reader promise</a> &nbsp;·&nbsp; <a href="{SITE}/privacy" style="color:{MUTED};">Privacy</a> &nbsp;·&nbsp; <a href="{SITE}/terms" style="color:{MUTED};">Terms</a>
    </p>
  </td></tr>
</table>
</td></tr></table>
</body></html>"""


def build_text(ed, picks: list, unsubscribe_url: str) -> str:
    lines = [f"PEANUTLIFE · {ed.day.strftime('%A %-d %B %Y')}", "",
             "Good morning. Start your day with how the world is healing.", "",
             f"Take the 2-minute morning ritual: {SITE}/?utm_source=email&utm_medium=ritual#ritual", ""]
    if ed.letter:
        lines += [ed.letter_title or "Today's ten", "", ed.letter, ""]
    for i, a in enumerate(picks, 1):
        e = a.enrichment or {}
        lines.append(f"{i}. {e.get('headline') or a.title}")
        if e.get("why_card"):
            lines.append(f"   Why it's good news: {e['why_card']}")
        lines.append(f"   {SITE}/story/{a.slug}?utm_source=email")
        lines.append("")
    lines += ["That's everything. You're all caught up.", "",
              f"Know someone who could use some good news? Send them {SITE}", "",
              f"Liked one? Tap the heart on its page and we follow the story for you: {SITE}/me", "",
              "Summaries are written with AI from each publisher's own reporting, and are not reviewed by a person",
              "before sending. The linked story is the source.", "",
              f"About: {SITE}/about  ·  Privacy: {SITE}/privacy  ·  Terms: {SITE}/terms", "",
              f"Unsubscribe: {unsubscribe_url}"]
    return "\n".join(lines)


def send_digest(edition: str = DIGEST_EDITION, test_email: str | None = None, force: bool = False) -> dict:
    """Send today's edition to every active subscriber who hasn't had it yet. Returns counts."""
    from src.config import config
    from src.editions import latest_edition, articles_by_ids
    from src.email_service import EmailService

    env = os.environ.get("FLASK_ENV", "production")
    cfg = config.get(env, config["production"])
    if not (cfg.MAIL_USERNAME and cfg.MAIL_PASSWORD):
        log_event("error", "digest: MAIL_USERNAME / MAIL_PASSWORD not set")
        return {"sent": 0, "failed": 0, "skipped": 0, "reason": "mail credentials not set"}

    ed = latest_edition(edition)
    if not ed or not ed.picks:
        return {"sent": 0, "failed": 0, "skipped": 0, "reason": f"no published {edition} edition"}
    picks = articles_by_ids(ed.picks)
    if not picks:
        return {"sent": 0, "failed": 0, "skipped": 0, "reason": "edition has no stories"}

    subject = subject_line(ed, picks)
    svc = EmailService(cfg)
    today = datetime.utcnow().date()

    if test_email:
        ok = svc.send_email(test_email, "[test] " + subject, build_html(ed, picks, f"{SITE}/unsubscribe/test"),
                            text_content=build_text(ed, picks, f"{SITE}/unsubscribe/test"))
        log_event("info", f"digest test to {test_email}: {'sent' if ok else 'failed: ' + str(svc.last_error)}")
        return {"sent": int(ok), "failed": int(not ok), "skipped": 0, "test": True, "error": svc.last_error}

    sent = failed = skipped = 0
    streak = 0
    for sub in EmailSubscriber.query.filter_by(is_active=True).order_by(EmailSubscriber.id).all():
        if streak >= 3:
            log_event("error", f"digest: stopped after 3 consecutive failures; last error: {svc.last_error}")
            break
        if not force and sub.last_sent_at and sub.last_sent_at.date() >= today:
            skipped += 1
            continue
        if not sub.unsubscribe_token:
            import secrets
            sub.unsubscribe_token = secrets.token_urlsafe(32)
        unsub = f"{SITE}/unsubscribe/{sub.unsubscribe_token}"
        ok = svc.send_email(sub.email, subject, build_html(ed, picks, unsub), text_content=build_text(ed, picks, unsub),
                            unsubscribe_url=unsub)
        if ok:
            sub.last_sent_at = datetime.utcnow()
            sub.total_emails_sent = (sub.total_emails_sent or 0) + 1
            sent += 1
            streak = 0
        else:
            failed += 1
            streak += 1
        db.session.commit()
    log_event("info", f"digest {edition} {ed.day}: sent {sent}, failed {failed}, already had it {skipped}"
              + (f"; last error: {svc.last_error}" if failed else ""))
    return {"sent": sent, "failed": failed, "skipped": skipped, "edition": edition, "day": ed.day.isoformat(), "error": svc.last_error}


BACKOFF_HOURS = 3  # after a mail-server failure, don't retry every hour from every process


def digest_due() -> bool:
    """True when it's past the send hour, someone still hasn't had today's edition, and we aren't backing off."""
    from datetime import timedelta
    from src.editions import latest_edition
    from src.models.article import PipelineEvent
    if os.environ.get("PEANUT_DIGEST", "1") != "1" or datetime.utcnow().hour < DIGEST_HOUR:
        return False
    recent_failure = (PipelineEvent.query.filter(PipelineEvent.kind == "error", PipelineEvent.message.like("digest%"),
                                                 PipelineEvent.at >= datetime.utcnow() - timedelta(hours=BACKOFF_HOURS)).first())
    if recent_failure:
        return False
    ed = latest_edition(DIGEST_EDITION)
    if not ed or ed.day != datetime.utcnow().date():
        return False
    today = datetime.utcnow().date()
    return db.session.query(EmailSubscriber.id).filter(
        EmailSubscriber.is_active.is_(True),
        (EmailSubscriber.last_sent_at.is_(None)) | (db.func.date(EmailSubscriber.last_sent_at) < today),
    ).first() is not None
