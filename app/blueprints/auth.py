"""
Blueprint برای احراز هویت
"""

from flask import Blueprint, request, jsonify, session
from app.models import User, db
from werkzeug.security import generate_password_hash, check_password_hash
import uuid
from datetime import datetime

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

@auth_bp.route('/register', methods=['POST'])
def register():
    """ثبت‌نام کاربر جدید"""
    try:
        data = request.get_json()
        
        # اعتبارسنجی
        required_fields = ['username', 'email', 'password']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'فیلد {field} الزامی است'}), 400
        
        # بررسی تکراری بودن
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'error': 'نام کاربری قبلاً ثبت شده است'}), 400
        
        if User.query.filter_by(email=data['email']).first():
            return jsonify({'error': 'ایمیل قبلاً ثبت شده است'}), 400
        
        # ایجاد کاربر
        user = User(
            id=str(uuid.uuid4()),
            username=data['username'],
            email=data['email'],
            full_name=data.get('full_name', ''),
            phone=data.get('phone', '')
        )
        user.set_password(data['password'])
        
        db.session.add(user)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'ثبت‌نام موفقیت‌آمیز بود',
            'user': user.to_dict()
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/login', methods=['POST'])
def login():
    """ورود کاربر"""
    try:
        data = request.get_json()
        
        if 'username' not in data or 'password' not in data:
            return jsonify({'error': 'نام کاربری و رمز عبور الزامی است'}), 400
        
        user = User.query.filter_by(username=data['username']).first()
        
        if not user or not user.check_password(data['password']):
            return jsonify({'error': 'نام کاربری یا رمز عبور اشتباه است'}), 401
        
        if not user.is_active:
            return jsonify({'error': 'حساب کاربری غیرفعال است'}), 403
        
        # ذخیره در session
        session['user_id'] = user.id
        session['username'] = user.username
        session['is_admin'] = user.is_admin
        
        return jsonify({
            'success': True,
            'message': 'ورود موفقیت‌آمیز',
            'user': user.to_dict()
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/logout', methods=['POST'])
def logout():
    """خروج کاربر"""
    session.clear()
    return jsonify({'success': True, 'message': 'با موفقیت خارج شدید'})

@auth_bp.route('/me', methods=['GET'])
def get_current_user():
    """دریافت اطلاعات کاربر جاری"""
    if 'user_id' not in session:
        return jsonify({'error': 'وارد سیستم نشده‌اید'}), 401
    
    user = User.query.get(session['user_id'])
    if not user:
        return jsonify({'error': 'کاربر یافت نشد'}), 404
    
    return jsonify({
        'success': True,
        'user': user.to_dict()
    })

@auth_bp.route('/update-profile', methods=['PUT'])
def update_profile():
    """بروزرسانی پروفایل کاربر"""
    if 'user_id' not in session:
        return jsonify({'error': 'وارد سیستم نشده‌اید'}), 401
    
    try:
        data = request.get_json()
        user = User.query.get(session['user_id'])
        
        if not user:
            return jsonify({'error': 'کاربر یافت نشد'}), 404
        
        # بروزرسانی فیلدها
        if 'full_name' in data:
            user.full_name = data['full_name']
        
        if 'phone' in data:
            user.phone = data['phone']
        
        if 'email' in data and data['email'] != user.email:
            if User.query.filter_by(email=data['email']).first():
                return jsonify({'error': 'ایمیل قبلاً ثبت شده است'}), 400
            user.email = data['email']
        
        if 'password' in data and data['password']:
            user.set_password(data['password'])
        
        user.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'پروفایل با موفقیت بروزرسانی شد',
            'user': user.to_dict()
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500