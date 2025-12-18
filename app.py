"""
SI-Medical-AI - سیستم جامع هوش مصنوعی پزشکی
ورژن 3.0.0
"""

import os
import logging
from datetime import datetime
from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash, send_file, abort
from flask_session import Session
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_compress import Compress
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
import tensorflow as tf
import numpy as np
import cv2
import openai
import json
import secrets
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import pandas as pd
from PIL import Image
import io
import base64
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
import psutil
import uuid

# تنظیمات لاگ
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# ایجاد برنامه Flask
app = Flask(__name__, 
            static_folder='app/static',
            template_folder='app/templates')

# پیکربندی
class Config:
    # امنیت
    SECRET_KEY = os.environ.get('SECRET_KEY', secrets.token_hex(32))
    SESSION_TYPE = 'filesystem'
    SESSION_PERMANENT = False
    SESSION_USE_SIGNER = True
    
    # دیتابیس
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL', 'sqlite:///medical_ai.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # فایل‌ها
    MAX_CONTENT_LENGTH = 20 * 1024 * 1024  # 20MB
    UPLOAD_FOLDER = 'app/static/uploads'
    MODEL_FOLDER = 'model'
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'bmp', 'tiff', 'webp'}
    
    # OpenAI
    OPENAI_API_KEY = os.environ.get('OPENAI_API_KEY', '')
    OPENAI_MODEL = os.environ.get('OPENAI_MODEL', 'gpt-4o-mini')
    OPENAI_TEMPERATURE = 0.7
    OPENAI_MAX_TOKENS = 1000
    
    # مدل
    IMG_SIZE = 224
    CONFIDENCE_THRESHOLD = 0.5

app.config.from_object(Config)

# ایجاد پوشه‌ها
for folder in [Config.UPLOAD_FOLDER, Config.MODEL_FOLDER, 'app/static/reports', 'logs']:
    os.makedirs(folder, exist_ok=True)

# افزونه‌ها
Session(app)
CORS(app)
Compress(app)
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# Rate Limiting
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://"
)

# تنظیم OpenAI
openai.api_key = Config.OPENAI_API_KEY

# مدل‌های دیتابیس
class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    full_name = db.Column(db.String(120))
    phone = db.Column(db.String(20))
    is_active = db.Column(db.Boolean, default=True)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # روابط
    predictions = db.relationship('Prediction', backref='user', lazy=True)
    chat_sessions = db.relationship('ChatSession', backref='user', lazy=True)
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'full_name': self.full_name,
            'is_admin': self.is_admin,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Prediction(db.Model):
    __tablename__ = 'predictions'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    image_path = db.Column(db.String(500), nullable=False)
    diagnosis = db.Column(db.String(100), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    risk_level = db.Column(db.String(50), nullable=False)
    raw_prediction = db.Column(db.Float, nullable=False)
    features = db.Column(db.Text)  # JSON as text
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'diagnosis': self.diagnosis,
            'confidence': self.confidence,
            'risk_level': self.risk_level,
            'image_url': f'/static/uploads/{os.path.basename(self.image_path)}',
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'features': json.loads(self.features) if self.features else {}
        }

class ChatSession(db.Model):
    __tablename__ = 'chat_sessions'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    session_id = db.Column(db.String(100), nullable=False)
    messages = db.Column(db.Text)  # JSON as text
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'session_id': self.session_id,
            'messages': json.loads(self.messages) if self.messages else [],
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

# مدیر مدل
class ModelManager:
    def __init__(self):
        self.model = None
        self.metadata = {}
        self.load_model()
    
    def load_model(self):
        """لود مدل با هندلینگ خطا"""
        try:
            model_path = os.path.join(Config.MODEL_FOLDER, 'skin_cancer_cnn.h5')
            metadata_path = os.path.join(Config.MODEL_FOLDER, 'model_metadata.json')
            
            if os.path.exists(model_path):
                self.model = tf.keras.models.load_model(model_path)
                logger.info(f"✅ مدل از {model_path} لود شد")
                
                if os.path.exists(metadata_path):
                    with open(metadata_path, 'r', encoding='utf-8') as f:
                        self.metadata = json.load(f)
                else:
                    self.metadata = {
                        'version': '1.0',
                        'created_at': datetime.now().isoformat(),
                        'description': 'مدل تشخیص سرطان پوست'
                    }
            else:
                logger.warning("⚠️ فایل مدل یافت نشد. استفاده از مدل Mock")
                self.create_mock_model()
                
        except Exception as e:
            logger.error(f"❌ خطا در لود مدل: {e}")
            self.create_mock_model()
    
    def create_mock_model(self):
        """ایجاد مدل Mock برای مواقع اضطراری"""
        model = tf.keras.Sequential([
            tf.keras.layers.Input(shape=(Config.IMG_SIZE, Config.IMG_SIZE, 3)),
            tf.keras.layers.GlobalAveragePooling2D(),
            tf.keras.layers.Dense(1, activation='sigmoid')
        ])
        model.compile(optimizer='adam', loss='binary_crossentropy')
        self.model = model
    
    def predict(self, image_array):
        """پیش‌بینی با مدل"""
        try:
            predictions = self.model.predict(image_array, verbose=0)
            confidence = float(predictions[0][0]) * 100
            
            if predictions[0][0] > Config.CONFIDENCE_THRESHOLD:
                diagnosis = "مشکوک به سرطان پوست"
                confidence_score = confidence
                risk_level = self.calculate_risk_level(confidence_score)
            else:
                diagnosis = "خوش‌خیم"
                confidence_score = 100 - confidence
                risk_level = "پایین"
            
            return {
                'diagnosis': diagnosis,
                'confidence': round(confidence_score, 2),
                'raw_prediction': float(predictions[0][0]),
                'risk_level': risk_level
            }
            
        except Exception as e:
            logger.error(f"❌ خطا در پیش‌بینی: {e}")
            return {
                'diagnosis': 'خطا در پردازش',
                'confidence': 0,
                'raw_prediction': 0,
                'risk_level': 'نامشخص'
            }
    
    def calculate_risk_level(self, confidence):
        """محاسبه سطح خطر"""
        if confidence > 80:
            return 'بالا'
        elif confidence > 60:
            return 'متوسط'
        elif confidence > 40:
            return 'پایین'
        else:
            return 'بسیار پایین'

# راه‌اندازی مدل منیجر
model_manager = ModelManager()

# پردازشگر تصویر
class ImageProcessor:
    @staticmethod
    def process_image(file_path):
        """پردازش پیشرفته تصویر"""
        try:
            img = cv2.imread(file_path)
            if img is None:
                raise ValueError("فایل تصویر نامعتبر است")
            
            original = img.copy()
            img = cv2.resize(img, (Config.IMG_SIZE, Config.IMG_SIZE))
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            
            # افزایش کنتراست
            lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)
            l, a, b = cv2.split(lab)
            clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
            l = clahe.apply(l)
            enhanced = cv2.merge([l, a, b])
            enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2RGB)
            
            enhanced = enhanced / 255.0
            
            features = {
                'brightness': np.mean(enhanced),
                'contrast': np.std(enhanced),
                'sharpness': ImageProcessor.calculate_sharpness(original),
                'color_variance': np.var(enhanced, axis=(0,1)).tolist()
            }
            
            return enhanced, features
            
        except Exception as e:
            logger.error(f"❌ خطا در پردازش تصویر: {e}")
            raise
    
    @staticmethod
    def calculate_sharpness(image):
        """محاسبه وضوح تصویر"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return cv2.Laplacian(gray, cv2.CV_64F).var()

# مدیر چت
class ChatManager:
    def __init__(self):
        self.system_prompt = """
        شما دکتر سایمکس، دستیار پزشکی هوش مصنوعی پیشرفته هستید.
        
        دستورالعمل‌ها:
        1. همیشه پاسخ‌های مفید و مبتنی بر شواهد ارائه دهید
        2. در صورت نیاز به موارد اورژانسی، کاربر را فوری به اورژانس ارجاع دهید
        3. هرگز تشخیص قطعی یا تجویز دارو ندهید
        4. به زبان فارسی واضح و ساده پاسخ دهید
        5. همدلانه و حرفه‌ای رفتار کنید
        
        تخصص: پوست و مو، تشخیص اولیه، راهنمایی سلامت عمومی
        """
    
    def get_response(self, user_input, conversation_id=None):
        """دریافت پاسخ از هوش مصنوعی"""
        try:
            if not Config.OPENAI_API_KEY:
                return "⚠️ سرویس مشاوره در حال حاضر در دسترس نیست."
            
            messages = [
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": user_input}
            ]
            
            response = openai.ChatCompletion.create(
                model=Config.OPENAI_MODEL,
                messages=messages,
                temperature=Config.OPENAI_TEMPERATURE,
                max_tokens=Config.OPENAI_MAX_TOKENS
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"❌ خطا در چت‌بات: {e}")
            return "⚠️ خطا در ارتباط با سرویس هوش مصنوعی. لطفاً مجدداً تلاش کنید."

chat_manager = ChatManager()

# دکوراتورهای امنیتی
def login_required(f):
    """نیاز به ورود به سیستم"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.is_json:
                return jsonify({'error': 'لطفاً ابتدا وارد شوید'}), 401
            flash('لطفاً ابتدا وارد شوید', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """نیاز به دسترسی ادمین"""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        user = User.query.get(session['user_id'])
        if not user or not user.is_admin:
            abort(403)
        return f(*args, **kwargs)
    return decorated_function

# توابع کمکی
def allowed_file(filename):
    """بررسی فرمت فایل"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

def get_recommendations(prediction):
    """دریافت توصیه‌ها بر اساس تشخیص"""
    if prediction['diagnosis'] == 'مشکوک به سرطان پوست':
        return [
            "در اسرع وقت به متخصص پوست مراجعه کنید",
            "از قرار گرفتن در معرض آفتاب خودداری کنید",
            "از کرم ضدآفتاب با SPF بالا استفاده کنید",
            "تغییرات پوستی را زیر نظر بگیرید",
            "در صورت تغییر رنگ، اندازه یا خونریزی فوری به پزشک مراجعه کنید"
        ]
    else:
        return [
            "معاینات دوره‌ای پوست انجام دهید",
            "از ضدآفتاب روزانه استفاده کنید",
            "سبک زندگی سالم داشته باشید",
            "در صورت مشاهده تغییرات غیرعادی به پزشک مراجعه کنید"
        ]

# روتهـا
@app.route('/')
def index():
    """صفحه اصلی"""
    return render_template('index.html',
                         model_loaded=model_manager.model is not None,
                         model_metadata=model_manager.metadata)

@app.route('/health')
def health_check():
    """بررسی سلامت سرویس"""
    status = {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'model': {
            'loaded': model_manager.model is not None,
            'version': model_manager.metadata.get('version'),
            'description': model_manager.metadata.get('description')
        },
        'services': {
            'openai': bool(Config.OPENAI_API_KEY),
            'database': True
        },
        'system': {
            'memory': psutil.virtual_memory().percent,
            'cpu': psutil.cpu_percent(),
            'disk': psutil.disk_usage('/').percent
        }
    }
    return jsonify(status)

@app.route('/api/predict', methods=['POST'])
@limiter.limit("10 per minute")
def api_predict():
    """API برای پیش‌بینی تصویر"""
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'هیچ تصویری ارسال نشده است'}), 400
        
        file = request.files['image']
        
        if file.filename == '':
            return jsonify({'error': 'نام فایل نامعتبر است'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'فرمت فایل پشتیبانی نمی‌شود'}), 400
        
        filename = secure_filename(f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}")
        filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        processed_img, features = ImageProcessor.process_image(filepath)
        img_array = np.expand_dims(processed_img, axis=0)
        
        prediction = model_manager.predict(img_array)
        
        recommendations = get_recommendations(prediction)
        
        return jsonify({
            'success': True,
            'prediction': prediction,
            'features': features,
            'recommendations': recommendations,
            'image_url': f'/static/uploads/{filename}',
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ خطا در API پیش‌بینی: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/chat', methods=['POST'])
@limiter.limit("30 per minute")
def api_chat():
    """API برای چت هوش مصنوعی"""
    try:
        data = request.get_json()
        if not data or 'message' not in data:
            return jsonify({'error': 'پیام ارسال نشده است'}), 400
        
        user_input = data['message'].strip()
        if not user_input:
            return jsonify({'error': 'پیام نمی‌تواند خالی باشد'}), 400
        
        response = chat_manager.get_response(user_input)
        
        return jsonify({
            'success': True,
            'response': response,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"❌ خطا در API چت: {e}")
        return jsonify({'error': 'خطا در پردازش درخواست'}), 500

@app.route('/login', methods=['GET', 'POST'])
def login():
    """ورود کاربر"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['is_admin'] = user.is_admin
            
            flash('ورود موفقیت‌آمیز بود!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('نام کاربری یا رمز عبور اشتباه است', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    """ثبت‌نام کاربر جدید"""
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        full_name = request.form.get('full_name')
        
        if password != confirm_password:
            flash('رمز عبور و تکرار آن مطابقت ندارند', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(username=username).first():
            flash('این نام کاربری قبلاً ثبت شده است', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('این ایمیل قبلاً ثبت شده است', 'error')
            return render_template('register.html')
        
        user = User(
            username=username,
            email=email,
            full_name=full_name
        )
        user.set_password(password)
        
        db.session.add(user)
        db.session.commit()
        
        flash('ثبت‌نام موفقیت‌آمیز بود! لطفاً وارد شوید', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/dashboard')
@login_required
def dashboard():
    """داشبورد کاربر"""
    user = User.query.get(session['user_id'])
    predictions = Prediction.query.filter_by(user_id=user.id).order_by(Prediction.created_at.desc()).limit(10).all()
    
    return render_template('dashboard.html',
                         user=user,
                         predictions=predictions)

@app.route('/logout')
def logout():
    """خروج کاربر"""
    session.clear()
    flash('با موفقیت خارج شدید', 'success')
    return redirect(url_for('index'))

@app.route('/about')
def about():
    """درباره ما"""
    return render_template('about.html')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    """تماس با ما"""
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        message = request.form.get('message')
        
        # در اینجا می‌توانید ایمیل ارسال کنید یا در دیتابیس ذخیره کنید
        flash('پیام شما با موفقیت ارسال شد. به زودی با شما تماس خواهیم گرفت.', 'success')
        return redirect(url_for('contact'))
    
    return render_template('contact.html')

@app.route('/admin')
@admin_required
def admin_dashboard():
    """داشبورد ادمین"""
    total_users = User.query.count()
    total_predictions = Prediction.query.count()
    recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
    recent_predictions = Prediction.query.order_by(Prediction.created_at.desc()).limit(10).all()
    
    return render_template('admin/dashboard.html',
                         total_users=total_users,
                         total_predictions=total_predictions,
                         recent_users=recent_users,
                         recent_predictions=recent_predictions)

@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    logger.error(f'500 Error: {error}')
    return render_template('500.html'), 500

@app.errorhandler(413)
def too_large(error):
    return jsonify({'error': 'حجم فایل بسیار بزرگ است (حداکثر 20MB)'}), 413

# راه‌اندازی اولیه دیتابیس
@app.before_first_request
def create_tables():
    """ایجاد جداول دیتابیس در اولین درخواست"""
    db.create_all()
    
    # ایجاد کاربر ادمین پیش‌فرض اگر وجود ندارد
    if not User.query.filter_by(username='admin').first():
        admin = User(
            username='admin',
            email='admin@si-medical-ai.com',
            full_name='مدیر سیستم',
            is_admin=True
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        logger.info("✅ کاربر ادمین ایجاد شد")

# اجرای برنامه
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') == 'development'
    
    app.run(
        host='0.0.0.0',
        port=port,
        debug=debug,
        threaded=True
    )