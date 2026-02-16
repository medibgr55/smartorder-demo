"""
Product routes for SmartOrder (demo/public version).

Exposes product listing endpoints for a tenant user and branch.
Returns sanitized data only (no sensitive fields).
"""

from flask import Blueprint
from utils.response import ok

from module.product.prod_service import get_product_tenant


product_bp = Blueprint("product", __name__)

@product_bp.route("/product/<int:id_user>/<int:id_cabang>", methods=["GET"])
def get_product_list(id_user: int, id_cabang: int):
    """Return list of products for the given tenant user and branch."""
    prods = get_product_tenant(id_user, id_cabang)
    return ok(prods)