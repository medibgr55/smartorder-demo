"""
Authentication and role guard utilities for SmartOrder (demo/public version).

Provides decorators to enforce session-based authentication and role-based
access control for office and kitchen web interfaces.
"""

from functools import wraps
from flask import render_template, session, redirect, abort, request

def office_required(*roles):
    """Ensure an office user session exists and has at least one of the required roles."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            """Validate office session and role authorization, otherwise redirect or forbid."""
            user = session.get("office_user")
            if not user:
                return redirect("/office/login")

            if roles and not any(r in user.get("roles", []) for r in roles):
                return render_template("role_forbidden.html"), 403

            return f(*args, **kwargs)
        return wrapper
    return decorator

def kitchen_required(*roles):
    """Ensure a kitchen user session exists and has at least one of the required roles."""
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            """Validate kitchen session and role authorization, otherwise redirect or forbid."""
            user = session.get("kitchen_user")
            if not user:
                return redirect("/kitchen/login")

            if roles and not any(r in user.get("roles", []) for r in roles):
                return render_template("role_forbidden.html"), 403

            return f(*args, **kwargs)
        return wrapper
    return decorator