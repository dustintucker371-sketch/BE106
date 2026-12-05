from werkzeug.security import check_password_hash
from datetime import datetime
from products_api.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def verify_password(self, password: str) -> bool:
        if not isinstance(password, str) or not self.password_hash:
            return False
        return check_password_hash(self.password_hash, password)
