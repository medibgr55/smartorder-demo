from datetime import date, timedelta
from decimal import Decimal
from psycopg2.errors import UniqueViolation
from typing import Optional

from db import global_cursor

PLATFORM_FEE_RATE = Decimal("0.02")


def generate_pencairan_range(
    user_id: int,
    max_date: Optional[date] = None
):
    """
    Generate daily payout (pencairan) records for each branch (id_cabang) for a given user.

    This demo version uses in-memory logic and a static platform fee rate.
    External integrations (bank transfer, payment gateway, etc.) are intentionally omitted.
    """
    results = {
        "generated": [],
        "skipped": [],
        "last_generated": None
    }

    if max_date is None:
        max_date = date.today() - timedelta(days=1)

    with global_cursor() as cur:
        cur.execute("""
            SELECT DISTINCT id_cabang
            FROM order_header
            WHERE user_id = %s
        """, (user_id,))
        cabang_rows = cur.fetchall()
        id_cabangs = [row["id_cabang"] for row in cabang_rows if row["id_cabang"] is not None]


        for id_cabang in id_cabangs:
            # ambil tanggal terakhir pencairan untuk cabang ini
            cur.execute("""
                SELECT MAX(tanggal_transaksi) AS last_date
                FROM pencairan
                WHERE user_id = %s AND id_cabang = %s
            """, (user_id, id_cabang))
            last_date = cur.fetchone()["last_date"]
            
            # tentukan start_date
            if last_date:
                start_date = last_date + timedelta(days=1)
            else:
                cur.execute("""
                    SELECT MIN(DATE(created_at)) AS first_order_date
                    FROM order_header
                    WHERE user_id = %s
                      AND id_cabang = %s
                      AND status_pembayaran = 1
                """, (user_id, id_cabang))
                r = cur.fetchone()
                if not r["first_order_date"]:
                    continue
                start_date = r["first_order_date"]

            if start_date > max_date:
                continue

            # loop per hari
            current = start_date
            while current <= max_date:
                cur.execute("""
                    SELECT COALESCE(SUM(total), 0) AS gross
                    FROM order_header
                    WHERE user_id = %s
                      AND id_cabang = %s
                      AND status_pembayaran = 1
                      AND DATE(created_at) = %s
                """, (user_id, id_cabang, current))

                gross = cur.fetchone()["gross"]

                if not gross or gross <= 0:
                    results["skipped"].append({"id_cabang": id_cabang, "tanggal": str(current)})
                    current += timedelta(days=1)
                    continue

                gross = Decimal(gross)
                fee = (gross * PLATFORM_FEE_RATE).quantize(Decimal("1."))
                net = gross - fee

                try:
                    cur.execute("""
                        INSERT INTO pencairan (
                            user_id,
                            id_cabang,
                            tanggal_transaksi,
                            total_gross,
                            fee_platform,
                            total_net,
                            bank_tujuan,
                            no_rekening,
                            nama_rekening,
                            status,
                            created_at,
                            updated_at
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s,
                            %s, %s, %s,
                            'clearing',
                            NOW(), NOW()
                        )
                    """, (
                        user_id,
                        id_cabang,
                        current,
                        gross,
                        fee,
                        net,
                        "",   # bank_tujuan kosong
                        "",   # no_rekening kosong
                        ""    # nama_rekening kosong
                    ))

                    results["generated"].append({"id_cabang": id_cabang, "tanggal": str(current)})
                    results["last_generated"] = str(current)

                except UniqueViolation:
                    results["skipped"].append({"id_cabang": id_cabang, "tanggal": str(current)})

                current += timedelta(days=1)

    return results