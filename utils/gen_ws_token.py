import secrets

def generate_ws_token():
    return secrets.token_urlsafe(32)