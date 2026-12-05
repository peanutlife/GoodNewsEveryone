# src/routes/auth.py

from flask import Blueprint, request, render_template, redirect, url_for, flash, session
from flask_login import login_user, logout_user, login_required, current_user
from src.models.user import User, Topic, db
from src.models.subscriber import EmailSubscriber
from src.shared_data import article_cache
import os
import re
import secrets

EMAIL_SHAPE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


auth_bp = Blueprint('auth', __name__, template_folder='../templates/auth')

@auth_bp.route('/signup', methods=['GET', 'POST'])
def signup():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        password_confirm = request.form.get('password_confirm')

        # Validate form data
        if not (username and email and password and password_confirm):
            flash('All fields are required', 'danger')
            return render_template('signup.html')

        if password != password_confirm:
            flash('Passwords do not match', 'danger')
            return render_template('signup.html')

        # Check if username or email already exists
        existing_user = User.query.filter(
            (User.username == username) | (User.email == email)
        ).first()

        if existing_user:
            flash('Username or email already registered', 'danger')
            return render_template('signup.html')

        # Create new user
        new_user = User(username=username, email=email)
        new_user.set_password(password)

        # Add default topics - we'll create a page later for them to select more
        default_topics = Topic.query.limit(3).all()
        for topic in default_topics:
            new_user.add_favorite_topic(topic)

        db.session.add(new_user)
        db.session.commit()

        # Log the user in
        login_user(new_user)
        flash('Your account has been created successfully!', 'success')
        return redirect(url_for('index'))

    # GET request - show signup form
    return render_template('signup.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        remember = 'remember' in request.form

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            login_user(user, remember=remember)
            user.last_login = db.func.now()
            db.session.commit()

            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password', 'danger')

    return render_template('login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out', 'info')
    return redirect(url_for('index'))

@auth_bp.route('/profile')
@login_required
def profile():
    # Get all topics for the user to choose from
    all_topics = Topic.query.all()

    # Get count of saved articles
    saved_count = current_user.saved_articles.count()

    return render_template('profile.html',
                          user=current_user,
                          all_topics=all_topics,
                          saved_count=saved_count)

@auth_bp.route('/update_profile', methods=['POST'])
@login_required
def update_profile():
    if request.method == 'POST':
        # Update email if provided and different
        email = request.form.get('email')
        if email and email != current_user.email:
            existing = User.query.filter_by(email=email).first()
            if existing and existing.id != current_user.id:
                flash('Email already in use', 'danger')
            else:
                current_user.email = email

        # Update password if provided
        password = request.form.get('password')
        password_confirm = request.form.get('password_confirm')
        if password:
            if password != password_confirm:
                flash('Passwords do not match', 'danger')
            else:
                current_user.set_password(password)
                flash('Password updated', 'success')

        # Update preferences
        current_user.email_notifications = 'email_notifications' in request.form
        current_user.daily_digest = 'daily_digest' in request.form
        current_user.dark_mode = 'dark_mode' in request.form
        try:
            inspiration_score = float(request.form.get('min_inspiration_score', 5.0))
            current_user.min_inspiration_score = max(min(inspiration_score, 10.0), 1.0)
        except ValueError:
            pass  # Invalid input, keep existing value

        # Update favorite topics
        selected_topics = request.form.getlist('topics')

        # Clear existing topics
        current_user.favorite_topics = []

        # Add selected topics
        for topic_name in selected_topics:
            topic = Topic.query.get(topic_name)
            if topic:
                current_user.add_favorite_topic(topic)

        db.session.commit()
        flash('Your profile has been updated', 'success')

    return redirect(url_for('auth.profile'))

@auth_bp.route('/saved_articles')
@login_required
def saved_articles():
    saved = current_user.saved_articles.order_by(db.desc('saved_at')).all()
    return render_template('saved_articles.html', articles=saved)

@auth_bp.route('/save_article', methods=['POST'])
@login_required
def save_article():
    if request.method == 'POST':
        article_link = request.form.get('article_link')
        article_title = request.form.get('article_title')
        topic_name = request.form.get('topic_name')

        if not (article_link and article_title):
            flash('Missing article information', 'danger')
            return redirect(request.referrer or url_for('index'))

        # Check if already saved
        existing = current_user.saved_articles.filter_by(article_link=article_link).first()
        if existing:
            flash('Article already saved', 'info')
        else:
            current_user.save_article(article_link, article_title, topic_name)
            flash('Article saved!', 'success')

    return redirect(request.referrer or url_for('index'))

@auth_bp.route('/remove_saved_article/<int:article_id>', methods=['POST'])
@login_required
def remove_saved_article(article_id):
    article = current_user.saved_articles.filter_by(id=article_id).first()

    if article:
        db.session.delete(article)
        db.session.commit()
        flash('Article removed from saved list', 'success')
    else:
        flash('Article not found', 'danger')

    return redirect(url_for('auth.saved_articles'))


def _deliverable_email(email):
    """Return the normalised address, or None when it's malformed or its domain can't receive mail."""
    from email_validator import validate_email, EmailNotValidError, EmailUndeliverableError
    if not email or len(email) > 254:
        return None
    try:
        return validate_email(email, check_deliverability=True).normalized
    except EmailUndeliverableError:
        return None
    except EmailNotValidError:
        return None
    except Exception:
        # DNS trouble on our side shouldn't turn a real reader away.
        return email if EMAIL_SHAPE.match(email) else None


@auth_bp.route('/subscribe', methods=['GET', 'POST'])
def subscribe():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()

        # Bots fill in every field; people never see this one.
        if request.form.get('website'):
            flash('Thank you. Ten good things and the daily letter will arrive each morning.', 'success')
            return redirect(url_for('site.home'))

        email = _deliverable_email(email)
        if not email:
            flash('That email address doesn\'t look like it can receive mail. Please check it and try again.', 'danger')
            return redirect(url_for('site.home', _anchor='subscribe'))

        # Check if already subscribed
        existing = EmailSubscriber.query.filter_by(email=email).first()
        if existing:
            if existing.is_active:
                flash('This email is already subscribed. Tomorrow\'s ten will arrive as usual.', 'info')
            else:
                existing.is_active = True
                db.session.commit()
                flash('Welcome back. Tomorrow\'s ten will be in your inbox.', 'success')
            return redirect(url_for('site.home'))

        # Create new subscriber
        subscriber = EmailSubscriber(
            email=email,
            unsubscribe_token=secrets.token_urlsafe(32)
        )
        db.session.add(subscriber)
        db.session.commit()

        flash('Thank you. Ten good things and the daily letter will arrive each morning.', 'success')
        return redirect(url_for('site.home'))

    return redirect(url_for('site.home', _anchor='subscribe'))


@auth_bp.route('/unsubscribe/<token>', methods=['GET', 'POST'])
def unsubscribe(token):
    subscriber = EmailSubscriber.query.filter_by(unsubscribe_token=token).first()

    if subscriber:
        subscriber.is_active = False
        db.session.commit()
    if request.method == 'POST':
        # One-click unsubscribe from the mail app (RFC 8058): no page, no confirmation step.
        return ('', 200)
    if subscriber:
        flash('Unsubscribed. No more emails from us.', 'info')
    else:
        flash('Invalid unsubscribe link', 'danger')

    return redirect(url_for('site.home'))

def init_topics():
    """Initialize topics for adult audience"""
    # Fallback emojis for topics
    fallback_icons = {
        'science': '1F52C',  # Microscope
        'technology': '1F4BB',  # Laptop
        'business': '1F4BC',  # Briefcase
        'health': '1F48A',  # Pill
        'environment': '1F331',  # Seedling
        'personal_growth': '1F4AA',  # Flexed biceps
        'social_impact': '1F91D',  # Handshake
        'culture': '1F3A8',  # Artist palette
        'travel': '2708-FE0F',  # Airplane
        'relationships': '2764-FE0F',  # Heart
        'sports': '26BD',  # Soccer ball
        'general': '1F389'  # Party popper
    }

    topics_to_create = [
        {"name": "science", "display_name": "Science & Discovery", "description": "Scientific breakthroughs and research"},
        {"name": "technology", "display_name": "Technology", "description": "Tech innovation and digital trends"},
        {"name": "business", "display_name": "Business & Career", "description": "Entrepreneurship and career success"},
        {"name": "health", "display_name": "Health & Wellness", "description": "Physical and mental wellbeing"},
        {"name": "environment", "display_name": "Environment", "description": "Sustainability and climate solutions"},
        {"name": "personal_growth", "display_name": "Personal Growth", "description": "Motivation and self-improvement"},
        {"name": "social_impact", "display_name": "Social Impact", "description": "Community and positive change"},
        {"name": "culture", "display_name": "Arts & Culture", "description": "Creative arts and cultural stories"},
        {"name": "travel", "display_name": "Travel & Adventure", "description": "Exploration and discovery"},
        {"name": "relationships", "display_name": "Relationships", "description": "Human connection and community"},
        {"name": "sports", "display_name": "Sports", "description": "Athletic achievements and comebacks"},
        {"name": "general", "display_name": "General", "description": "Inspiring stories from all areas"}
    ]

    for topic_data in topics_to_create:
        existing = Topic.query.get(topic_data["name"])
        if not existing:
            icon_hex = fallback_icons.get(topic_data["name"])
            icon_path = f"/openmoji/color/svg/{icon_hex}.svg" if icon_hex else None

            new_topic = Topic(
                name=topic_data["name"],
                display_name=topic_data["display_name"],
                description=topic_data["description"],
                icon_path=icon_path
            )
            db.session.add(new_topic)

    db.session.commit()