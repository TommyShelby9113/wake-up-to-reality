"""
Blueprint برای آنالیز تصویر
"""

from flask import Blueprint, request, jsonify, current_app
import os
import cv2
import numpy as np
from datetime import datetime
from werkzeug.utils import secure_filename
from app.utils.image_processor import ImageProcessor
from app.utils.model_manager import model_manager
import json

analyze_bp = Blueprint('analyze', __name__, url_prefix='/api/analyze')

@analyze_bp.route('/predict', methods=['POST'])
def predict():
    """پیش‌بینی سرطان پوست از تصویر"""
    try:
        if 'image' not in request.files:
            return jsonify({'error': 'هیچ تصویری ارسال نشده است'}), 400
        
        file = request.files['image']
        
        if file.filename == '':
            return jsonify({'error': 'نام فایل نامعتبر است'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'فرمت فایل پشتیبانی نمی‌شود'}), 400
        
        # ذخیره فایل
        filename = secure_filename(f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}")
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # پردازش تصویر
        processed_img, features = ImageProcessor.process_image(filepath)
        img_array = np.expand_dims(processed_img, axis=0)
        
        # پیش‌بینی
        prediction = model_manager.predict(img_array)
        
        # دریافت توصیه‌ها
        recommendations = get_recommendations(prediction)
        
        # ذخیره در تاریخچه (اگر کاربر وارد شده باشد)
        if 'user_id' in request.form:
            from app.models import Prediction, db
            prediction_record = Prediction(
                user_id=request.form['user_id'],
                image_path=filepath,
                diagnosis=prediction['diagnosis'],
                confidence=prediction['confidence'],
                risk_level=prediction['risk_level'],
                raw_prediction=prediction['raw_prediction'],
                features=json.dumps(features)
            )
            db.session.add(prediction_record)
            db.session.commit()
        
        return jsonify({
            'success': True,
            'prediction': prediction,
            'features': features,
            'recommendations': recommendations,
            'image_url': f'/static/uploads/{filename}',
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        current_app.logger.error(f"خطا در پیش‌بینی: {e}")
        return jsonify({'error': str(e)}), 500

@analyze_bp.route('/history', methods=['GET'])
def get_history():
    """دریافت تاریخچه پیش‌بینی‌های کاربر"""
    try:
        user_id = request.args.get('user_id')
        if not user_id:
            return jsonify({'error': 'شناسه کاربر الزامی است'}), 400
        
        from app.models import Prediction
        predictions = Prediction.query.filter_by(user_id=user_id)\
            .order_by(Prediction.created_at.desc()).all()
        
        return jsonify({
            'success': True,
            'predictions': [p.to_dict() for p in predictions],
            'count': len(predictions)
        })
        
    except Exception as e:
        current_app.logger.error(f"خطا در دریافت تاریخچه: {e}")
        return jsonify({'error': str(e)}), 500

def allowed_file(filename):
    """بررسی فرمت فایل"""
    allowed_extensions = {'png', 'jpg', 'jpeg', 'bmp', 'tiff', 'webp'}
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in allowed_extensions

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