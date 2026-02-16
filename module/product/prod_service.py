
"""
Product service layer for SmartOrder (demo/public version).

Provides transformation helpers for product listing and detail retrieval
for a given tenant user and branch. Returns sanitized data only.
"""

from module.product.prod_repo import get_product_by_id, get_product_list
from typing import Dict, List, Optional


def get_product_tenant(user_id: int, id_cabang: int) -> Dict[str, List[Dict]]:
    """Return product list and categories for a tenant branch."""
    products = get_product_list(user_id, id_cabang)
    if not products:
        return {
           "products": [],
            "kategori": []
        }
    
    prods = []
    for product in products:
        prods.append({
            "id_barang": product.get('id_row_barang'),
            "nama_barang": product.get('nama_barang'),
            "kode_barang": product.get('kode_barang'),
            "harga": int(product.get('harga') or 0),
            "foto": product.get('foto'),
            "nama_satuan": product.get('nama_satuan'),
            "nama_kategori": product.get('nama_kategori'),
            "id_satuan": product.get('id_satuan'),
            "ppn": product.get('ppn')
        })
    kategori = [
        {
            "id_kategori": cat_id,
            "nama_kategori": cat_name
        }
        for cat_id, cat_name in {
            (p.get("id_kategori_barang"), p.get("nama_kategori"))
            for p in products
        }
    ]
    result = {
        "products": prods,
        "kategori": kategori
    }
    return result


def s_get_product_tenant_by_id(user_id: int, id_cabang: int, id_barang: int) -> Dict[str, Dict]:
    """Return single product detail for a tenant branch by id."""
    product = get_product_by_id(user_id, id_cabang, id_barang)
    if not product:
        return {
           "products": {}
        }
    prods = {
        "id_barang": product.get('id_row_barang'),
        "nama_barang": product.get('nama_barang'),
        "kode_barang": product.get('kode_barang'),
        "harga": int(product.get('harga') or 0),
        "foto": product.get('foto'),
        "nama_satuan": product.get('nama_satuan'),
        "nama_kategori": product.get('nama_kategori'),
        "id_satuan": product.get('id_satuan'),
        "ppn": product.get('ppn')
    }
    result = {
        "products": prods,
    }
    return result


def get_kategori_list(user_id: int, id_cabang: int) -> List[Dict]:
    """Return unique category list for a tenant branch."""
    products = get_product_list(user_id, id_cabang)
    if not products:
        return []
    categories = [
        {
            "kategori_id": cat_id,
            "nama_kategori": cat_name
        }
        for cat_id, cat_name in {
            (p.get("id_kategori_barang"), p.get("nama_kategori"))
            for p in products
        }
    ]
    return categories
