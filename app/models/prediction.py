"""
مدل پیش‌بینی
"""

from app import db
import uuid
from datetime import datetime
import json

class Prediction(db.Model):
    __tablename__ = 'predictions'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False, index=True)
    
    # اطلاعات تصویر
    image_filename = db.Column(db.String(500), nullable=False)
    image_size = db.Column(db.Integer)  # اندازه به بایت
    image_dimensions = db.Column(db.String(50))  # e.g., "1920x1080"
    image_format = db.Column(db.String(10))
    
    # نتایج پیش‌بینی
    diagnosis = db.Column(db.String(100), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    risk_level = db.Column(db.String(50), nullable=False)  # high, medium, low
    raw_prediction = db.Column(db.Float, nullable=False)  # خروجی خام مدل
    
    # ویژگی‌های تصویر
    features = db.Column(db.Text)  # JSON ویژگی‌های استخراج شده
    
    # اطلاعات اضافی
    notes = db.Column(db.Text)
    doctor_review = db.Column(db.Text)
    review_status = db.Column(db.String(20), default='pending')  # pending, reviewed, confirmed
    
    # زمان‌ها
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    reviewed_at = db.Column(db.DateTime)
    
    # شاخص‌ها
    __table_args__ = (
        db.Index('idx_user_created', 'user_id', 'created_at'),
        db.Index('idx_diagnosis', 'diagnosis'),
        db.Index('idx_risk_level', 'risk_level'),
    )
    
    def __repr__(self):
        return f'<Prediction {self.id} - {self.diagnosis}>'
    
    def to_dict(self):
        """تبدیل به دیکشنری"""
        features = json.loads(self.features) if self.features else {}
        
        return {
            'id': self.id,
            'user_id': self.user_id,
            'image_url': f'/static/uploads/{self.image_filename}',
            'image_info': {
                'size': self.image_size,
                'dimensions': self.image_dimensions,
                'format': self.image_format
            },
            'diagnosis': self.diagnosis,
            'confidence': self.confidence,
            'risk_level': self.risk_level,
            'features': features,
            'notes': self.notes,
            'doctor_review': self.doctor_review,
            'review_status': self.review_status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'reviewed_at': self.reviewed_at.isoformat() if self.reviewed_at else None,
            'recommendations': self.get_recommendations()
        }
    
    def get_recommendations(self):
        """دریافت توصیه‌ها بر اساس تشخیص"""
        if self.diagnosis == 'مشکوک به سرطان پوست':
            return [
                "در اسرع وقت به متخصص پوست مراجعه کنید",
                "از قرار گرفتن در معرض آفتاب خودداری کنید",
                "از کرم ضدآفتاب با SPF بالا استفاده کنید",
                "تغییرات پوستی را زیر نظر بگیرید"
            ]
        else:
            return [
                "معاینات دوره‌ای پوست انجام دهید",
                "از ضدآفتاب روزانه استفاده کنید",
                "سبک زندگی سالم داشته باشید"
            ]
    
    def mark_as_reviewed(self, doctor_review):
        """علامت‌گذاری به عنوان بررسی شده"""
        self.review_status = 'reviewed'
        self.doctor_review = doctor_review
        self.reviewed_at = datetime.utcnow()
    
    def confirm_diagnosis(self, confirmed_diagnosis):
        """تأیید تشخیص توسط پزشک"""
        self.diagnosis = confirmed_diagnosis
        self.review_status = 'confirmed'
        self.reviewed_at = datetime.utcnow()
    
    def add_note(self, note):
        """افزودن یادداشت"""
        if self.notes:
            self.notes += f"\n{datetime.now().strftime('%Y-%m-%d %H:%M')}: {note}"
        else:
            self.notes = f"{datetime.now().strftime('%Y-%m-%d %H:%M')}: {note}"
    
    @staticmethod
    def get_user_predictions(user_id, limit=20, offset=0):
        """دریافت پیش‌بینی‌های کاربر"""
        return Prediction.query.filter_by(user_id=user_id)\
            .order_by(Prediction.created_at.desc())\
            .limit(limit).offset(offset).all()
    
    @staticmethod
    def get_recent_predictions(limit=10):
        """دریافت آخرین پیش‌بینی‌ها"""
        return Prediction.query.order_by(Prediction.created_at.desc())\
            .limit(limit).all()
    
    @staticmethod
    def get_statistics():
        """دریافت آمار پیش‌بینی‌ها"""
        from sqlalchemy import func
        
        stats = db.session.query(
            func.count(Prediction.id).label('total'),
            func.avg(Prediction.confidence).label('avg_confidence'),
            func.count(Prediction.id).filter(Prediction.diagnosis == 'مشکوک به سرطان پوست').label('malignant_count'),
            func.count(Prediction.id).filter(Prediction.diagnosis == 'خوش‌خیم').label('benign_count')
        ).first()
        
        return {
            'total': stats.total or 0,
            'average_confidence': round(stats.avg_confidence or 0, 2),
            'malignant_percentage': round((stats.malignant_count or 0) / (stats.total or 1) * 100, 2),
            'benign_percentage': round((stats.benign_count or 0) / (stats.total or 1) * 100, 2)
        }