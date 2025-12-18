"""
Blueprint برای چت بات
"""

from flask import Blueprint, request, jsonify, current_app
from app.utils.chat_handler import chat_manager
from app.models import ChatSession, db
import json
from datetime import datetime

chat_bp = Blueprint('chat', __name__, url_prefix='/api/chat')

@chat_bp.route('/send', methods=['POST'])
def send_message():
    """ارسال پیام به چت بات"""
    try:
        data = request.get_json()
        
        if not data or 'message' not in data:
            return jsonify({'error': 'پیام ارسال نشده است'}), 400
        
        user_input = data['message'].strip()
        if not user_input:
            return jsonify({'error': 'پیام نمی‌تواند خالی باشد'}), 400
        
        user_id = data.get('user_id')
        session_id = data.get('session_id', f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
        
        # دریافت پاسخ از چت بات
        response = chat_manager.get_response(user_input, session_id)
        
        # ذخیره در دیتابیس اگر user_id وجود دارد
        if user_id:
            save_chat_message(user_id, session_id, user_input, response)
        
        return jsonify({
            'success': True,
            'response': response,
            'session_id': session_id,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        current_app.logger.error(f"خطا در چت: {e}")
        return jsonify({'error': 'خطا در پردازش درخواست'}), 500

@chat_bp.route('/sessions', methods=['GET'])
def get_sessions():
    """دریافت سشن‌های چت کاربر"""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({'error': 'شناسه کاربر الزامی است'}), 400
        
        sessions = ChatSession.query.filter_by(user_id=user_id)\
            .order_by(ChatSession.updated_at.desc()).all()
        
        return jsonify({
            'success': True,
            'sessions': [s.to_dict() for s in sessions],
            'count': len(sessions)
        })
        
    except Exception as e:
        current_app.logger.error(f"خطا در دریافت سشن‌ها: {e}")
        return jsonify({'error': str(e)}), 500

@chat_bp.route('/session/<session_id>', methods=['GET'])
def get_session_messages(session_id):
    """دریافت پیام‌های یک سشن خاص"""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({'error': 'شناسه کاربر الزامی است'}), 400
        
        session = ChatSession.query.filter_by(
            user_id=user_id,
            session_id=session_id
        ).first()
        
        if not session:
            return jsonify({'error': 'سشن یافت نشد'}), 404
        
        return jsonify({
            'success': True,
            'session': session.to_dict()
        })
        
    except Exception as e:
        current_app.logger.error(f"خطا در دریافت سشن: {e}")
        return jsonify({'error': str(e)}), 500

@chat_bp.route('/suggestions', methods=['GET'])
def get_suggestions():
    """دریافت پیشنهادات برای شروع چت"""
    suggestions = [
        "علائم سرطان پوست چیست؟",
        "چگونه از پوست خود محافظت کنم؟",
        "تفاوت خال معمولی و سرطانی چیست؟",
        "چه زمانی باید به پزشک مراجعه کنم؟",
        "راه‌های پیشگیری از سرطان پوست چیست؟",
        "آیا ضایعه پوستی من خطرناک است؟",
        "نحوه معاینه پوست در خانه چگونه است؟",
        "عوامل خطر سرطان پوست کدامند؟"
    ]
    
    return jsonify({
        'success': True,
        'suggestions': suggestions
    })

def save_chat_message(user_id, session_id, user_message, ai_response):
    """ذخیره پیام چت در دیتابیس"""
    try:
        # بررسی وجود سشن
        session = ChatSession.query.filter_by(
            user_id=user_id,
            session_id=session_id
        ).first()
        
        if not session:
            # ایجاد سشن جدید
            session = ChatSession(
                user_id=user_id,
                session_id=session_id,
                messages=json.dumps([])
            )
            db.session.add(session)
        
        # افزودن پیام‌ها
        messages = json.loads(session.messages)
        messages.append({
            'role': 'user',
            'content': user_message,
            'timestamp': datetime.now().isoformat()
        })
        messages.append({
            'role': 'assistant',
            'content': ai_response,
            'timestamp': datetime.now().isoformat()
        })
        
        # محدود کردن تعداد پیام‌ها
        if len(messages) > 50:
            messages = messages[-50:]
        
        session.messages = json.dumps(messages, ensure_ascii=False)
        session.updated_at = datetime.utcnow()
        
        db.session.commit()
        
    except Exception as e:
        current_app.logger.error(f"خطا در ذخیره چت: {e}")