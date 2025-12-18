"""
مدل چت
"""

from app import db
import uuid
from datetime import datetime
import json

class ChatSession(db.Model):
    __tablename__ = 'chat_sessions'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False, index=True)
    session_id = db.Column(db.String(100), nullable=False, index=True)
    
    # اطلاعات سشن
    title = db.Column(db.String(200))
    category = db.Column(db.String(50))  # general, diagnosis, treatment, etc.
    language = db.Column(db.String(10), default='fa')
    
    # پیام‌ها
    messages = db.Column(db.Text, default='[]')  # JSON array of messages
    
    # آمار
    message_count = db.Column(db.Integer, default=0)
    token_count = db.Column(db.Integer, default=0)
    
    # وضعیت
    is_active = db.Column(db.Boolean, default=True)
    is_archived = db.Column(db.Boolean, default=False)
    
    # زمان‌ها
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_message_at = db.Column(db.DateTime)
    
    # شاخص‌ها
    __table_args__ = (
        db.Index('idx_user_session', 'user_id', 'session_id'),
        db.Index('idx_user_updated', 'user_id', 'updated_at'),
    )
    
    def __repr__(self):
        return f'<ChatSession {self.session_id}>'
    
    def to_dict(self, include_messages=True):
        """تبدیل به دیکشنری"""
        data = {
            'id': self.id,
            'user_id': self.user_id,
            'session_id': self.session_id,
            'title': self.title or f'مکالمه {self.created_at.strftime("%Y-%m-%d %H:%M")}',
            'category': self.category,
            'language': self.language,
            'message_count': self.message_count,
            'token_count': self.token_count,
            'is_active': self.is_active,
            'is_archived': self.is_archived,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'last_message_at': self.last_message_at.isoformat() if self.last_message_at else None
        }
        
        if include_messages:
            data['messages'] = json.loads(self.messages) if self.messages else []
        
        return data
    
    def add_message(self, role, content, tokens=0):
        """افزودن پیام به سشن"""
        messages = json.loads(self.messages) if self.messages else []
        
        message = {
            'id': str(uuid.uuid4()),
            'role': role,  # user, assistant, system
            'content': content,
            'timestamp': datetime.utcnow().isoformat(),
            'tokens': tokens
        }
        
        messages.append(message)
        
        # محدود کردن تعداد پیام‌ها
        if len(messages) > 100:
            messages = messages[-100:]
        
        self.messages = json.dumps(messages, ensure_ascii=False)
        self.message_count = len(messages)
        self.token_count += tokens
        self.last_message_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
    
    def update_title(self, title):
        """بروزرسانی عنوان سشن"""
        self.title = title
        self.updated_at = datetime.utcnow()
    
    def archive(self):
        """بایگانی کردن سشن"""
        self.is_archived = True
        self.is_active = False
        self.updated_at = datetime.utcnow()
    
    def activate(self):
        """فعال کردن سشن"""
        self.is_active = True
        self.updated_at = datetime.utcnow()
    
    def get_summary(self):
        """دریافت خلاصه مکالمه"""
        messages = json.loads(self.messages) if self.messages else []
        if not messages:
            return "مکالمه خالی"
        
        # اولین پیام کاربر
        for msg in messages:
            if msg['role'] == 'user':
                return msg['content'][:100] + "..."
        
        return "مکالمه بدون پیام کاربر"
    
    @staticmethod
    def create_session(user_id, title=None, category='general'):
        """ایجاد سشن جدید"""
        session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        
        session = ChatSession(
            user_id=user_id,
            session_id=session_id,
            title=title,
            category=category
        )
        
        db.session.add(session)
        db.session.commit()
        
        return session
    
    @staticmethod
    def get_user_sessions(user_id, active_only=True, limit=20, offset=0):
        """دریافت سشن‌های کاربر"""
        query = ChatSession.query.filter_by(user_id=user_id)
        
        if active_only:
            query = query.filter_by(is_active=True)
        
        return query.order_by(ChatSession.updated_at.desc())\
            .limit(limit).offset(offset).all()
    
    @staticmethod
    def get_session_by_id(user_id, session_id):
        """دریافت سشن با شناسه"""
        return ChatSession.query.filter_by(
            user_id=user_id,
            session_id=session_id
        ).first()