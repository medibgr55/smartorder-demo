"""
Role helper utilities for SmartOrder (demo/public version).

Provides simple helpers to check session-based roles for kitchen and office
interfaces. These functions are used by templates and views to determine
access rights and UI visibility.
"""

from flask import session

def has_any_role_kitchen(*roles: str) -> bool:
    """Return True if the current kitchen user has at least one of the given roles."""
    user = session.get("kitchen_user")
    if not user:
        return False
    return any(r in user.get("roles", []) for r in roles)

def has_role_kitchen(role_name: str) -> bool:
    """Return True if the current kitchen user has the specified role."""
    user = session.get("kitchen_user")
    if not user:
        return False
    return role_name in user.get("roles", [])

def has_any_role_office(*roles: str) -> bool:
    """Return True if the current office user has at least one of the given roles."""
    user = session.get("office_user")
    if not user:
        return False
    return any(r in user.get("roles", []) for r in roles)

def has_role_office(role_name: str) -> bool:
    """Return True if the current office user has the specified role."""
    user = session.get("office_user")
    if not user:
        return False
    return role_name in user.get("roles", [])