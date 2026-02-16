from flask import current_app

def get_redis():
    return current_app.config["SESSION_REDIS"]