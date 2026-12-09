from functools import wraps

from flask import current_app, g, jsonify, request
import jwt


def jwt_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        parts = auth_header.split()
        if len(parts) != 2 or parts[0] != "Bearer" or not parts[1].strip():
            return jsonify({"error": "unauthorized"}), 401

        token = parts[1].strip()
        try:
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET_KEY"],
                algorithms=["HS256"],
            )
            user_id = int(payload["sub"])
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "token_expired"}), 401
        except (jwt.PyJWTError, KeyError, TypeError, ValueError):
            return jsonify({"error": "invalid_token"}), 401

        g.current_user_id = user_id
        return fn(*args, **kwargs)

    return wrapper
