"""
API guard utilities for SmartOrder (demo/public version).

Provides decorators to enforce JWT authentication and role-based access
for kitchen or internal endpoints.
"""

from functools import wraps
from flask import jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt

def api_kitchen_required(*roles):
    """Ensure the request has a valid JWT and contains at least one of the required roles."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()

            user_roles = claims.get("roles", [])
            if roles and not any(r in user_roles for r in roles):
                return jsonify({
                    "status": "FORBIDDEN",
                    "message": "Role not permitted"
                }), 403

            return fn(*args, **kwargs)
        return wrapper
    return decorator