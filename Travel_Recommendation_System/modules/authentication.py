"""User registration, authentication, profile preferences, and session guards."""

from __future__ import annotations

from functools import wraps
from typing import Callable

from flask import flash, redirect, request, session, url_for
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from werkzeug.security import check_password_hash, generate_password_hash

from database.models import User, UserProfile


def register_user(
    db: Session,
    username: str,
    email: str,
    password: str,
    full_name: str = "",
    preferred_categories: str = "temple,nature,heritage",
    home_city: str = "",
) -> tuple[User | None, str | None]:
    """Create a new user account with hashed password and profile."""
    clean_username = username.strip()
    clean_email = email.strip().lower()

    if len(clean_username) < 3:
        return None, "Username must be at least 3 characters."
    if "@" not in clean_email or "." not in clean_email:
        return None, "Please enter a valid email address."
    if len(password) < 6:
        return None, "Password must be at least 6 characters."

    existing = db.scalar(
        select(User).where(or_(User.username == clean_username, User.email == clean_email))
    )
    if existing:
        return None, "An account with that username or email already exists."

    user = User(
        username=clean_username,
        email=clean_email,
        password_hash=generate_password_hash(password),
        role="user",
    )
    db.add(user)
    db.flush()

    profile = UserProfile(
        user_id=user.id,
        full_name=full_name.strip() or clean_username,
        preferred_categories=preferred_categories.strip() or "temple,nature,heritage",
        home_city=home_city.strip(),
        privacy_level="friends",
    )
    db.add(profile)
    db.flush()
    return user, None


def authenticate_user(db: Session, identifier: str, password: str) -> User | None:
    """Verify user credentials by email or username."""
    clean = identifier.strip()
    if not clean or not password:
        return None
    user = db.scalar(
        select(User).where(or_(User.email == clean.lower(), User.username == clean))
    )
    if user and check_password_hash(user.password_hash, password):
        return user
    return None


def update_user_preferences(
    db: Session,
    user_id: int,
    full_name: str,
    preferred_categories: list[str],
    home_city: str,
    privacy_level: str = "friends",
) -> None:
    """Update a user's profile interests and privacy settings."""
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))
    cats = ",".join(sorted({c.strip().lower() for c in preferred_categories if c.strip()}))
    if not profile:
        profile = UserProfile(
            user_id=user_id,
            full_name=full_name.strip(),
            preferred_categories=cats or "temple,nature,heritage",
            home_city=home_city.strip(),
            privacy_level=privacy_level if privacy_level in {"public", "friends", "private"} else "friends",
        )
        db.add(profile)
    else:
        profile.full_name = full_name.strip() or profile.full_name
        if cats:
            profile.preferred_categories = cats
        profile.home_city = home_city.strip()
        if privacy_level in {"public", "friends", "private"}:
            profile.privacy_level = privacy_level
    db.flush()


def login_required(view_func: Callable) -> Callable:
    """Protect routes requiring an authenticated user session."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in to continue.", "info")
            return redirect(url_for("login", next=request.full_path.rstrip("?")))
        return view_func(*args, **kwargs)

    return wrapped
