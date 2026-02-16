import random

SAFE_CHARS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
def generate_order_number(user_id, prefix="SO", length=6):
    rand = "".join(random.choices(SAFE_CHARS, k=length))
    return f"{prefix}-{user_id}-{rand}"


ALL_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
def generate_id_trans(length=15):
    rand = "".join(random.choices(ALL_CHARS, k=length))
    return rand

