"""
اعتبارسنجی داده‌ها
"""

import re
import json
from typing import Dict, Any, Tuple, Optional
from datetime import datetime, date
import logging

logger = logging.getLogger(__name__)

class Validator:
    """کلاس اعتبارسنجی داده‌ها"""
    
    @staticmethod
    def validate_email(email: str) -> Tuple[bool, str]:
        """اعتبارسنجی ایمیل"""
        if not email:
            return False, "ایمیل نمی‌تواند خالی باشد"
        
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        
        if not re.match(pattern, email):
            return False, "فرمت ایمیل نامعتبر است"
        
        return True, "ایمیل معتبر"
    
    @staticmethod
    def validate_username(username: str) -> Tuple[bool, str]:
        """اعتبارسنجی نام کاربری"""
        if not username:
            return False, "نام کاربری نمی‌تواند خالی باشد"
        
        if len(username) < 3:
            return False, "نام کاربری باید حداقل ۳ کاراکتر باشد"
        
        if len(username) > 30:
            return False, "نام کاربری نمی‌تواند بیشتر از ۳۰ کاراکتر باشد"
        
        pattern = r'^[a-zA-Z0-9_.-]+$'
        if not re.match(pattern, username):
            return False, "نام کاربری فقط می‌تواند شامل حروف انگلیسی، اعداد و ._- باشد"
        
        return True, "نام کاربری معتبر"
    
    @staticmethod
    def validate_password(password: str) -> Tuple[bool, str]:
        """اعتبارسنجی رمز عبور"""
        if not password:
            return False, "رمز عبور نمی‌تواند خالی باشد"
        
        if len(password) < 8:
            return False, "رمز عبور باید حداقل ۸ کاراکتر باشد"
        
        # بررسی پیچیدگی
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(not c.isalnum() for c in password)
        
        score = sum([has_upper, has_lower, has_digit, has_special])
        
        if score < 3:
            return False, "رمز عبور باید شامل حروف بزرگ، کوچک، اعداد و علائم خاص باشد"
        
        return True, "رمز عبور معتبر"
    
    @staticmethod
    def validate_phone(phone: str) -> Tuple[bool, str]:
        """اعتبارسنجی شماره تلفن"""
        if not phone:
            return True, "شماره تلفن اختیاری است"  # اختیاری
        
        # حذف فاصله و کاراکترهای خاص
        phone = re.sub(r'[^\d]', '', phone)
        
        if len(phone) < 10:
            return False, "شماره تلفن باید حداقل ۱۰ رقم باشد"
        
        if len(phone) > 15:
            return False, "شماره تلفن نمی‌تواند بیشتر از ۱۵ رقم باشد"
        
        # بررسی کد کشور (برای ایران)
        if phone.startswith('98'):
            if len(phone) != 12:  # 98 + 10 رقم
                return False, "شماره تلفن ایرانی باید ۱۲ رقم باشد (با کد کشور)"
        
        return True, "شماره تلفن معتبر"
    
    @staticmethod
    def validate_date(date_str: str, format: str = '%Y-%m-%d') -> Tuple[bool, str]:
        """اعتبارسنجی تاریخ"""
        if not date_str:
            return True, "تاریخ اختیاری است"
        
        try:
            datetime.strptime(date_str, format)
            
            # بررسی تاریخ منطقی (نه آینده خیلی دور)
            date_obj = datetime.strptime(date_str, format).date()
            if date_obj > date.today():
                return False, "تاریخ نمی‌تواند از امروز بزرگتر باشد"
            
            # بررسی سن (حداقل 1 سال، حداکثر 150 سال)
            age = (date.today() - date_obj).days // 365
            if age < 1:
                return False, "سن باید حداقل ۱ سال باشد"
            if age > 150:
                return False, "سن نمی‌تواند بیشتر از ۱۵۰ سال باشد"
            
            return True, "تاریخ معتبر"
        except ValueError:
            return False, f"فرمت تاریخ نامعتبر است. باید به صورت {format} باشد"
    
    @staticmethod
    def validate_json(json_str: str) -> Tuple[bool, str]:
        """اعتبارسنجی JSON"""
        if not json_str:
            return True, "JSON اختیاری است"
        
        try:
            json.loads(json_str)
            return True, "JSON معتبر"
        except json.JSONDecodeError as e:
            return False, f"JSON نامعتبر: {str(e)}"
    
    @staticmethod
    def validate_image_file(filename: str, allowed_extensions: set) -> Tuple[bool, str]:
        """اعتبارسنجی فایل تصویر"""
        if not filename:
            return False, "نام فایل نمی‌تواند خالی باشد"
        
        if '.' not in filename:
            return False, "فایل باید پسوند داشته باشد"
        
        ext = filename.rsplit('.', 1)[1].lower()
        
        if ext not in allowed_extensions:
            return False, f"فرمت فایل مجاز نیست. فرمت‌های مجاز: {', '.join(allowed_extensions)}"
        
        # بررسی طول نام فایل
        if len(filename) > 255:
            return False, "نام فایل بسیار طولانی است"
        
        # بررسی کاراکترهای نامعتبر
        invalid_chars = ['\\', '/', ':', '*', '?', '"', '<', '>', '|']
        for char in invalid_chars:
            if char in filename:
                return False, f"نام فایل شامل کاراکتر نامعتبر '{char}' است"
        
        return True, "نام فایل معتبر"
    
    @staticmethod
    def validate_blood_type(blood_type: str) -> Tuple[bool, str]:
        """اعتبارسنجی گروه خونی"""
        if not blood_type:
            return True, "گروه خونی اختیاری است"
        
        valid_types = ['A+', 'A-', 'B+', 'B-', 'AB+', 'AB-', 'O+', 'O-']
        
        if blood_type.upper() not in valid_types:
            return False, f"گروه خونی نامعتبر. گروه‌های معتبر: {', '.join(valid_types)}"
        
        return True, "گروه خونی معتبر"
    
    @staticmethod
    def validate_gender(gender: str) -> Tuple[bool, str]:
        """اعتبارسنجی جنسیت"""
        if not gender:
            return True, "جنسیت اختیاری است"
        
        valid_genders = ['male', 'female', 'other']
        
        if gender.lower() not in valid_genders:
            return False, f"جنسیت نامعتبر. مقادیر معتبر: {', '.join(valid_genders)}"
        
        return True, "جنسیت معتبر"
    
    @staticmethod
    def validate_language(lang: str) -> Tuple[bool, str]:
        """اعتبارسنجی زبان"""
        if not lang:
            return True, "زبان اختیاری است"
        
        supported_languages = ['fa', 'en', 'ar']
        
        if lang.lower() not in supported_languages:
            return False, f"زبان پشتیبانی نمی‌شود. زبان‌های پشتیبانی شده: {', '.join(supported_languages)}"
        
        return True, "زبان معتبر"
    
    @staticmethod
    def validate_user_data(data: Dict[str, Any]) -> Tuple[bool, Dict[str, str]]:
        """اعتبارسنجی جامع داده‌های کاربر"""
        errors = {}
        
        # اعتبارسنجی ایمیل
        if 'email' in data:
            is_valid, message = Validator.validate_email(data['email'])
            if not is_valid:
                errors['email'] = message
        
        # اعتبارسنجی نام کاربری
        if 'username' in data:
            is_valid, message = Validator.validate_username(data['username'])
            if not is_valid:
                errors['username'] = message
        
        # اعتبارسنجی رمز عبور
        if 'password' in data:
            is_valid, message = Validator.validate_password(data['password'])
            if not is_valid:
                errors['password'] = message
        
        # اعتبارسنجی تلفن
        if 'phone' in data:
            is_valid, message = Validator.validate_phone(data['phone'])
            if not is_valid and message != "شماره تلفن اختیاری است":
                errors['phone'] = message
        
        # اعتبارسنجی تاریخ تولد
        if 'date_of_birth' in data:
            is_valid, message = Validator.validate_date(data['date_of_birth'])
            if not is_valid and message != "تاریخ اختیاری است":
                errors['date_of_birth'] = message
        
        # اعتبارسنجی گروه خونی
        if 'blood_type' in data:
            is_valid, message = Validator.validate_blood_type(data['blood_type'])
            if not is_valid and message != "گروه خونی اختیاری است":
                errors['blood_type'] = message
        
        # اعتبارسنجی جنسیت
        if 'gender' in data:
            is_valid, message = Validator.validate_gender(data['gender'])
            if not is_valid and message != "جنسیت اختیاری است":
                errors['gender'] = message
        
        # اعتبارسنجی زبان
        if 'language' in data:
            is_valid, message = Validator.validate_language(data['language'])
            if not is_valid and message != "زبان اختیاری است":
                errors['language'] = message
        
        return len(errors) == 0, errors
    
    @staticmethod
    def sanitize_input(input_str: str) -> str:
        """پاکسازی ورودی کاربر"""
        if not input_str:
            return ""
        
        # حذف تگ‌های HTML
        cleaned = re.sub(r'<[^>]*>', '', input_str)
        
        # حذف اسکریپت‌های خطرناک
        cleaned = re.sub(r'javascript:', '', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'on\w+=', '', cleaned, flags=re.IGNORECASE)
        
        # حذف کاراکترهای کنترل
        cleaned = ''.join(char for char in cleaned if ord(char) >= 32 or char in '\n\r\t')
        
        # محدود کردن طول
        if len(cleaned) > 10000:
            cleaned = cleaned[:10000]
        
        return cleaned.strip()
    
    @staticmethod
    def validate_api_key(api_key: str) -> bool:
        """اعتبارسنجی API Key"""
        if not api_key:
            return False
        
        # بررسی طول و فرمت کلی
        if len(api_key) < 20 or len(api_key) > 200:
            return False
        
        # بررسی کاراکترهای معتبر
        pattern = r'^[a-zA-Z0-9\-_\.]+$'
        if not re.match(pattern, api_key):
            return False
        
        return True