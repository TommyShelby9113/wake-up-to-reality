"""
مدل کاربر
"""

from app import db
import uuid
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(200), nullable=False)
    full_name = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    date_of_birth = db.Column(db.Date)
    gender = db.Column(db.String(10))  # male, female, other
    blood_type = db.Column(db.String(5))
    allergies = db.Column(db.Text)
    medical_history = db.Column(db.Text)
    
    # تنظیمات کاربر
    language = db.Column(db.String(10), default='fa')
    theme = db.Column(db.String(20), default='light')
    notifications = db.Column(db.Boolean, default=True)
    
    # وضعیت
    is_active = db.Column(db.Boolean, default=True)
    is_verified = db.Column(db.Boolean, default=False)
    is_admin = db.Column(db.Boolean, default=False)
    last_login = db.Column(db.DateTime)
    
    # زمان‌ها
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # روابط
    predictions = db.relationship('Prediction', backref='user', lazy=True, cascade='all, delete-orphan')
    chat_sessions = db.relationship('ChatSession', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<User {self.username}>'
    
    def set_password(self, password):
        """تنظیم رمز عبور"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """بررسی رمز عبور"""
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self, include_sensitive=False):
        """تبدیل به دیکشنری"""
        data = {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'full_name': self.full_name,
            'phone': self.phone,
            'gender': self.gender,
            'blood_type': self.blood_type,
            'language': self.language,
            'theme': self.theme,
            'is_active': self.is_active,
            'is_verified': self.is_verified,
            'is_admin': self.is_admin,
            'last_login': self.last_login.isoformat() if self.last_login else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'prediction_count': len(self.predictions),
            'chat_session_count': len(self.chat_sessions)
        }
        
        if include_sensitive:
            data.update({
                'address': self.address,
                'date_of_birth': self.date_of_birth.isoformat() if self.date_of_birth else None,
                'allergies': self.allergies,
                'medical_history': self.medical_history,
                'notifications': self.notifications
            })
        
        return data
    
    def update_last_login(self):
        """بروزرسانی زمان آخرین ورود"""
        self.last_login = datetime.utcnow()
        db.session.commit()
    
    def deactivate(self):
        """غیرفعال کردن کاربر"""
        self.is_active = False
        self.updated_at = datetime.utcnow()
    
    def activate(self):
        """فعال کردن کاربر"""
        self.is_active = True
        self.updated_at = datetime.utcnow()
    
    def verify(self):
        """تأیید ایمیل کاربر"""
        self.is_verified = True
        self.updated_at = datetime.utcnow()
    
    @staticmethod
    def find_by_username(username):
        """پیدا کردن کاربر با نام کاربری"""
        return User.query.filter_by(username=username).first()
    
    @staticmethod
    def find_by_email(email):
        """پیدا کردن کاربر با ایمیل"""
        return User.query.filter_by(email=email).first()
    
    @staticmethod
    def search(query, limit=20):
        """جستجوی کاربران"""
        return User.query.filter(
            (User.username.ilike(f'%{query}%')) |
            (User.email.ilike(f'%{query}%')) |
            (User.full_name.ilike(f'%{query}%'))
        ).limit(limit).all()