"""Enriched article and daily edition storage.

Articles come in from RSS, get judged and written up by Claude once, and are
then assembled into per-edition daily lists (Global / US / East Asia).
"""
from datetime import datetime

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import JSON

from src.models.user import db

# JSON column type that works on Postgres (JSONB) and SQLite (JSON) for tests.
JSONType = JSON().with_variant(JSONB(), "postgresql")

SECTIONS = {
    "kids": "Good news for kids",
    "politics": "Laws and leaders: good news in politics",
    "nature": "Good news in nature",
    "sports": "Great news in sports",
    "science": "Science and discovery",
    "health": "Health breakthroughs",
    "space": "Space and the universe",
    "animals": "Good news for animals",
    "planet": "Planet wins: climate, energy and conservation",
    "schools": "Schools and learning",
    "kindness": "Everyday kindness",
    "culture": "Culture and ideas",
    "progress": "Progress",
}

# Short labels and icons for the section widgets. Plain emoji: universal, no dependency, nothing robotic.
SECTION_META = {
    "kids": {"short": "For kids", "icon": "🎈"},
    "politics": {"short": "Laws & leaders", "icon": "🏛️"},
    "nature": {"short": "Nature", "icon": "🌿"},
    "sports": {"short": "Sports", "icon": "⚽"},
    "science": {"short": "Science", "icon": "🔬"},
    "health": {"short": "Health", "icon": "🩺"},
    "space": {"short": "Space", "icon": "🪐"},
    "animals": {"short": "Animals", "icon": "🐾"},
    "planet": {"short": "Planet wins", "icon": "🌍"},
    "schools": {"short": "Schools", "icon": "🏫"},
    "kindness": {"short": "Kindness", "icon": "💛"},
    "culture": {"short": "Culture & ideas", "icon": "🎨"},
    "progress": {"short": "Progress", "icon": "🚀"},
}

REGIONS = ["global", "us", "canada", "uk", "eu", "russia", "east_asia", "sea", "south_asia",
           "oceania", "mideast", "africa", "latam"]

# Told to the model so story_region is where the story happened, not who reported it.
REGION_GUIDE = (
    "Where the story happened (not the publisher's country). us = United States; "
    "canada = Canada, Mexico and the rest of North America, Central America and the Caribbean; "
    "uk = United Kingdom and Ireland; eu = the rest of Europe, including Ukraine, Turkey, Iceland, Norway, Switzerland; "
    "russia = Russia, Belarus, the Caucasus and Central Asia; "
    "east_asia = ONLY Japan, South Korea, North Korea, China, Taiwan, Hong Kong, Macau, Mongolia; "
    "sea = Southeast Asia: Singapore, Malaysia, Indonesia, Thailand, Vietnam, the Philippines, Cambodia, Laos, Myanmar, Brunei, Timor-Leste; "
    "south_asia = India, Pakistan, Bangladesh, Sri Lanka, Nepal, Bhutan, Maldives, Afghanistan; "
    "oceania = Australia, New Zealand and the Pacific islands; mideast = the Middle East; "
    "africa = all of Africa; latam = South America; "
    "global = worldwide, several continents, space, or no specific place."
)


class Article(db.Model):
    __tablename__ = "articles"

    id = db.Column(db.String(32), primary_key=True)  # md5 of the link
    link = db.Column(db.Text, nullable=False, unique=True)
    title = db.Column(db.Text, nullable=False)
    summary = db.Column(db.Text, default="")
    image_url = db.Column(db.Text)
    source_name = db.Column(db.String(120), index=True)
    source_url = db.Column(db.Text)
    source_region = db.Column(db.String(20), index=True)
    source_quality = db.Column(db.String(10), default="standard")
    published = db.Column(db.DateTime, index=True)
    fetched_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Stage 1: cheap batched vetting on title + opening lines. Null until triaged.
    triage = db.Column(db.String(8), index=True)  # yes | maybe | no
    triage_score = db.Column(db.Float)  # 0-10 quick estimate
    triaged_at = db.Column(db.DateTime)

    # Stage 2: Claude's full judgement and writing. Null until enriched.
    enriched_at = db.Column(db.DateTime, index=True)
    enrich_model = db.Column(db.String(60))
    is_good_news = db.Column(db.Boolean, index=True)
    confidence = db.Column(db.Float)  # 0-1
    score = db.Column(db.Float, index=True)  # 0-10 editorial strength
    section = db.Column(db.String(20), index=True)
    story_region = db.Column(db.String(20), index=True)  # where the story happened
    kid_safe = db.Column(db.Boolean, default=False)
    read_minutes = db.Column(db.Integer, default=3)
    slug = db.Column(db.String(90), index=True)
    enrichment = db.Column(JSONType)  # headline, one_line, in_short, why_card, why_long, before, now, action, kid_version, keywords

    # Follow-ups: later articles that continue this story.
    follows_id = db.Column(db.String(32), db.ForeignKey("articles.id"), nullable=True, index=True)

    def as_card(self):
        e = self.enrichment or {}
        return {
            "id": self.id,
            "slug": self.slug,
            "link": self.link,
            "title": e.get("headline") or self.title,
            "original_title": self.title,
            "one_line": e.get("one_line", ""),
            "why_card": e.get("why_card", ""),
            "action": e.get("action"),
            "image_url": self.image_url,
            "source_name": self.source_name,
            "section": self.section,
            "section_name": SECTIONS.get(self.section, "Today"),
            "region": self.story_region,
            "read_minutes": self.read_minutes or 3,
            "published": self.published,
            "score": self.score,
            "kid_safe": self.kid_safe,
        }


class Edition(db.Model):
    """One day's list for one edition (global / us / asia)."""

    __tablename__ = "editions"

    id = db.Column(db.Integer, primary_key=True)
    day = db.Column(db.Date, nullable=False, index=True)
    edition = db.Column(db.String(10), nullable=False, index=True)
    built_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(12), default="draft")  # draft | published
    letter = db.Column(db.Text)
    letter_title = db.Column(db.String(200))
    standfirsts = db.Column(JSONType)  # {section: text}
    picks = db.Column(JSONType)  # ordered list of article ids (the ten)
    section_picks = db.Column(JSONType)  # {section: [ids]}
    mood_orders = db.Column(JSONType)  # {"calm": [ids], "lift": [ids]}

    __table_args__ = (db.UniqueConstraint("day", "edition", name="uq_edition_day"),)


class Follow(db.Model):
    """A reader asked to be told when a story has a next chapter."""

    __tablename__ = "follows"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), nullable=False, index=True)
    article_id = db.Column(db.String(32), db.ForeignKey("articles.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    notified_at = db.Column(db.DateTime)
    token = db.Column(db.String(64), unique=True)

    __table_args__ = (db.UniqueConstraint("email", "article_id", name="uq_follow"),)


class PipelineEvent(db.Model):
    """Short log lines written by the pipeline and scheduler, readable from any process on /_pipeline."""
    __tablename__ = "pipeline_events"

    id = db.Column(db.Integer, primary_key=True)
    at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    kind = db.Column(db.String(12))  # error | stage | decision | info
    message = db.Column(db.Text)
    pid = db.Column(db.Integer)


def log_event(kind: str, message: str) -> None:
    """Best-effort: never let logging break the pipeline."""
    import os
    from flask import has_app_context
    if not has_app_context():
        return
    try:
        db.session.add(PipelineEvent(kind=kind, message=(message or "")[:2000], pid=os.getpid()))
        db.session.commit()
    except Exception:  # noqa: BLE001
        db.session.rollback()


class Visit(db.Model):
    """One row per reader per day. The id is a random cookie value, never an IP address or a name."""
    __tablename__ = "visits"
    day = db.Column(db.Date, primary_key=True)
    vid = db.Column(db.String(32), primary_key=True)


def count_visit(day, vid: str) -> None:
    """Best effort: record that this reader was here today. Duplicates are expected and ignored."""
    try:
        db.session.add(Visit(day=day, vid=vid))
        db.session.commit()
    except Exception:  # noqa: BLE001  (duplicate key, or a hiccup; never break the page for a counter)
        db.session.rollback()


FEELINGS = {
    "calmer": {"icon": "😌", "label": "Calmer"},
    "better": {"icon": "🙂", "label": "Better"},
    "same": {"icon": "😐", "label": "About the same"},
    "meh": {"icon": "😕", "label": "Not really"},
}


class Feeling(db.Model):
    """How a reader felt after today's ten. One row per reader per day, keyed by the random visit cookie."""
    __tablename__ = "feelings"
    day = db.Column(db.Date, primary_key=True)
    vid = db.Column(db.String(32), primary_key=True)
    feeling = db.Column(db.String(12), nullable=False)
    edition = db.Column(db.String(16))
    at = db.Column(db.DateTime, default=datetime.utcnow)
    user_id = db.Column(db.Integer, index=True)  # set when the reader is signed in, so the trail follows them


class JournalEntry(db.Model):
    """'One good thing' entries for signed-in readers. Private to the account; never shown to anyone else."""
    __tablename__ = "journal_entries"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, index=True, nullable=False)
    day = db.Column(db.Date, nullable=False)
    text = db.Column(db.Text, nullable=False)
    at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint("user_id", "day", name="uq_journal_user_day"),)


class Like(db.Model):
    """A reader tapped ♥ on a story: keep an eye on it for them. Keyed by the random visit cookie;
    user_id is set when they are signed in, so the list follows them and we can email a next chapter."""
    __tablename__ = "likes"
    id = db.Column(db.Integer, primary_key=True)
    vid = db.Column(db.String(32), index=True)
    user_id = db.Column(db.Integer, index=True)
    article_id = db.Column(db.String(32), db.ForeignKey("articles.id"), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    seen_at = db.Column(db.DateTime)      # last time the reader opened My page (new-chapter badges count from here)
    notified_at = db.Column(db.DateTime)  # last chapter email, so each chapter is mailed once
    __table_args__ = (db.UniqueConstraint("vid", "article_id", name="uq_like_vid_article"),)


def thread_root(a: "Article", hops: int = 8) -> "Article":
    """Follow follows_id up to the first story in a thread. New chapters point at the root, but be tolerant."""
    seen = {a.id}
    while a.follows_id and hops > 0:
        parent = db.session.get(Article, a.follows_id)
        if not parent or parent.id in seen:
            break
        a, hops = parent, hops - 1
        seen.add(a.id)
    return a


def thread_for(root: "Article") -> list["Article"]:
    """The root plus every later chapter, oldest first."""
    chapters = Article.query.filter_by(follows_id=root.id).order_by(Article.published.asc()).all()
    return [root] + chapters
