
from datetime import datetime, timedelta

def parse_xendit_paid_at_to_wib_date(paid_at_str: str):
    # Xendit always UTC
    dt_utc = datetime.fromisoformat(
        paid_at_str.replace("Z", "+00:00")
    )

    # convert to WIB
    dt_wib = dt_utc + timedelta(hours=7)

    # STRIP TZINFO !!!
    dt_wib_naive = dt_wib.replace(tzinfo=None)

    return dt_wib_naive, dt_wib_naive.date()