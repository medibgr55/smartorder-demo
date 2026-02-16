from flask import jsonify

def ok(data, status=200):
    return jsonify({
        "status": "OK",
        "data": data
    }), status

def nok(data, status=200, msg='Something went wrong'):
    return jsonify({
        "status": "NOK",
        "msg": msg
    }), status

