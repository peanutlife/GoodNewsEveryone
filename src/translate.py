"""Language editions (/es, /hi): translate the day's global ten with one batched Haiku call per language.

Only the reader-facing lines are translated (headline, one line, why it's good,
the three bullets, the longer why). They are stored on the article under
enrichment[<lang>], so a story is translated once however many days it is shown.
Cost: one call a day for at most ten stories, a cent or two on Haiku.
"""
from __future__ import annotations

import json
import logging

from src.enrich import EDITOR_MODEL, _client, has_api_key
from src.models.article import Article
from src.models.user import db

logger = logging.getLogger(__name__)

FIELDS = ("headline", "one_line", "why_card", "why_long")

_BASE = (
    "You translate a good-news site's story summaries from English into {lang} for {readers}. "
    "{style} Keep it cheeky where the English is cheeky, never crude. Translate meaning, not word "
    "for word, and keep headlines short. Keep names of people, places and organisations, spelling them "
    "the way {lang} newspapers usually do. Add nothing that is not in the English."
)

LANGUAGES = {
    "es": _BASE.format(lang="Spanish", readers="readers across Latin America, Spain and the US",
                       style="Use clear, warm, neutral Spanish (no regional slang, no vosotros), the way a friendly newspaper would write."),
    "hi": _BASE.format(lang="Hindi", readers="readers across India and the Hindi-speaking world",
                       style="Use simple, warm, everyday Hindi in Devanagari, the way a friendly Hindi newspaper writes; "
                             "keep common English words Indians use every day (such as AI, app, vaccine) where they read more naturally."),
}

SCHEMA = {
    "type": "object",
    "properties": {
        "stories": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "headline": {"type": "string"},
                    "one_line": {"type": "string"},
                    "why_card": {"type": "string"},
                    "why_long": {"type": "string"},
                    "in_short": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["id", "headline", "one_line", "why_card", "why_long", "in_short"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["stories"],
    "additionalProperties": False,
}


def _source(a: Article) -> dict:
    e = a.enrichment or {}
    d = {"id": a.id, "headline": e.get("headline") or a.title}
    for k in FIELDS[1:]:
        d[k] = e.get(k) or ""
    d["in_short"] = list(e.get("in_short") or [])
    return d


def _call(items: list[dict], lang: str = "es") -> list[dict]:
    response = _client().messages.create(
        model=EDITOR_MODEL,
        max_tokens=8000,
        system=LANGUAGES[lang],
        messages=[{"role": "user", "content": "Translate each story. Return every id.\n\n" + json.dumps(items, ensure_ascii=False)}],
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
    )
    text = next((b.text for b in response.content if b.type == "text"), "")
    return json.loads(text).get("stories", [])


def translate_articles(articles: list[Article], dry_run: bool = False, lang: str = "es") -> int:
    """Give each article a version in `lang` if it has none. Returns how many were added."""
    todo = [a for a in articles if not (a.enrichment or {}).get(lang)]
    if not todo:
        return 0
    items = [_source(a) for a in todo]
    if dry_run or not has_api_key():
        out = [dict(i, _model="dry-run") for i in items]  # no key: the English stands in, so pages still render
    else:
        try:
            out = _call(items, lang)
        except Exception as e:  # noqa: BLE001  (a missing translation never stops the paper)
            logger.warning("%s translation failed: %r", lang, e)
            return 0
    by_id = {a.id: a for a in todo}
    n = 0
    for t in out:
        a = by_id.get(t.get("id"))
        if not a or not t.get("headline"):
            continue
        es = {k: t.get(k, "") for k in FIELDS}
        es["in_short"] = list(t.get("in_short") or [])[:3]
        es["_model"] = t.get("_model") or EDITOR_MODEL
        a.enrichment = {**(a.enrichment or {}), lang: es}  # reassign so the JSON column is saved
        n += 1
    db.session.commit()
    return n


def translate_edition(edition: str = "global", dry_run: bool = False, lang: str | None = None) -> int:
    """Translate an edition's ten into one language, or every language when lang is None."""
    from src.editions import articles_by_ids, latest_edition
    ed = latest_edition(edition)
    if not ed:
        return 0
    picks = articles_by_ids(ed.picks or [])
    return sum(translate_articles(picks, dry_run=dry_run, lang=l) for l in ([lang] if lang else LANGUAGES))
