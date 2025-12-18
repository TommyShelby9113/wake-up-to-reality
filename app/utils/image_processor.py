"""
پردازشگر تصویر
"""

import cv2
import numpy as np
from PIL import Image as PILImage
import io
import base64
from typing import Tuple, Dict, Any
import logging

logger = logging.getLogger(__name__)

class ImageProcessor:
    """کلاس پردازش تصویر برای تشخیص سرطان پوست"""
    
    def __init__(self, img_size: int = 224):
        self.img_size = img_size
    
    def process_image(self, image_path: str) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        پردازش تصویر برای مدل
        
        Args:
            image_path: مسیر فایل تصویر
            
        Returns:
            tuple: (تصویر پردازش شده, ویژگی‌های استخراج شده)
        """
        try:
            # خواندن تصویر
            img = cv2.imread(image_path)
            if img is None:
                raise ValueError("فایل تصویر نامعتبر است")
            
            # ذخیره نسخه اصلی برای ویژگی‌ها
            original = img.copy()
            
            # اعمال پیش‌پردازش‌ها
            img = self._preprocess_image(img)
            
            # استخراج ویژگی‌ها
            features = self._extract_features(original)
            
            return img, features
            
        except Exception as e:
            logger.error(f"خطا در پردازش تصویر: {e}")
            raise
    
    def _preprocess_image(self, img: np.ndarray) -> np.ndarray:
        """پیش‌پردازش تصویر برای مدل"""
        # تغییر اندازه
        img = cv2.resize(img, (self.img_size, self.img_size))
        
        # تبدیل به RGB
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # افزایش کنتراست (CLAHE)
        img = self._apply_clahe(img)
        
        # حذف نویز
        img = cv2.fastNlMeansDenoisingColored(img, None, 10, 10, 7, 21)
        
        # افزایش شارپنس
        img = self._sharpen_image(img)
        
        # نرمال‌سازی
        img = img / 255.0
        
        return img
    
    def _apply_clahe(self, img: np.ndarray) -> np.ndarray:
        """اعمال CLAHE برای بهبود کنتراست"""
        lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)
        l, a, b = cv2.split(lab)
        
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        
        enhanced = cv2.merge([l, a, b])
        enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2RGB)
        
        return enhanced
    
    def _sharpen_image(self, img: np.ndarray) -> np.ndarray:
        """افزایش وضوح تصویر"""
        kernel = np.array([[-1, -1, -1],
                           [-1,  9, -1],
                           [-1, -1, -1]])
        return cv2.filter2D(img, -1, kernel)
    
    def _extract_features(self, img: np.ndarray) -> Dict[str, Any]:
        """استخراج ویژگی‌های تصویر"""
        try:
            # ویژگی‌های رنگ
            hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
            lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
            
            # ویژگی‌های بافت
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            
            features = {
                # آمار رنگ
                'color_mean': np.mean(img, axis=(0, 1)).tolist(),
                'color_std': np.std(img, axis=(0, 1)).tolist(),
                'hue_mean': np.mean(hsv[:, :, 0]),
                'saturation_mean': np.mean(hsv[:, :, 1]),
                'value_mean': np.mean(hsv[:, :, 2]),
                'lightness_mean': np.mean(lab[:, :, 0]),
                
                # ویژگی‌های بافت
                'brightness': np.mean(gray),
                'contrast': np.std(gray),
                'sharpness': self._calculate_sharpness(gray),
                'entropy': self._calculate_entropy(gray),
                
                # ویژگی‌های هندسی
                'aspect_ratio': img.shape[1] / img.shape[0],
                'area': img.shape[0] * img.shape[1],
                'symmetry_score': self._calculate_symmetry(gray),
                
                # ویژگی‌های آماری
                'skewness': self._calculate_skewness(gray),
                'kurtosis': self._calculate_kurtosis(gray)
            }
            
            return features
            
        except Exception as e:
            logger.error(f"خطا در استخراج ویژگی‌ها: {e}")
            return {}
    
    def _calculate_sharpness(self, gray_img: np.ndarray) -> float:
        """محاسبه وضوح تصویر"""
        return cv2.Laplacian(gray_img, cv2.CV_64F).var()
    
    def _calculate_entropy(self, gray_img: np.ndarray) -> float:
        """محاسبه آنتروپی تصویر"""
        hist = cv2.calcHist([gray_img], [0], None, [256], [0, 256])
        hist = hist / hist.sum()
        hist = hist[hist > 0]
        return -np.sum(hist * np.log2(hist))
    
    def _calculate_symmetry(self, gray_img: np.ndarray) -> float:
        """محاسبه تقارن تصویر"""
        h, w = gray_img.shape
        left = gray_img[:, :w//2]
        right = gray_img[:, w//2:]
        right_flipped = cv2.flip(right, 1)
        
        if left.shape[1] != right_flipped.shape[1]:
            right_flipped = cv2.resize(right_flipped, (left.shape[1], left.shape[0]))
        
        mse = np.mean((left - right_flipped) ** 2)
        return 1 / (1 + mse)
    
    def _calculate_skewness(self, data: np.ndarray) -> float:
        """محاسده چولگی"""
        data = data.flatten()
        mean = np.mean(data)
        std = np.std(data)
        if std == 0:
            return 0
        return np.mean(((data - mean) / std) ** 3)
    
    def _calculate_kurtosis(self, data: np.ndarray) -> float:
        """محاسده کشیدگی"""
        data = data.flatten()
        mean = np.mean(data)
        std = np.std(data)
        if std == 0:
            return 0
        return np.mean(((data - mean) / std) ** 4) - 3
    
    def validate_image(self, image_path: str) -> Tuple[bool, str]:
        """اعتبارسنجی تصویر"""
        try:
            img = cv2.imread(image_path)
            if img is None:
                return False, "فایل تصویر نامعتبر است"
            
            h, w = img.shape[:2]
            
            # بررسی ابعاد
            if h < 50 or w < 50:
                return False, "ابعاد تصویر بسیار کوچک است (حداقل 50x50 پیکسل)"
            
            if h > 5000 or w > 5000:
                return False, "ابعاد تصویر بسیار بزرگ است"
            
            # بررسی نسبت ابعاد
            aspect_ratio = w / h
            if aspect_ratio > 5 or aspect_ratio < 0.2:
                return False, "نسبت ابعاد تصویر نامناسب است"
            
            # بررسی کانال‌های رنگی
            if len(img.shape) != 3 or img.shape[2] != 3:
                return False, "تصویر باید رنگی (RGB) باشد"
            
            # بررسی کیفیت تصویر
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            sharpness = self._calculate_sharpness(gray)
            
            if sharpness < 10:
                return False, "وضوح تصویر بسیار پایین است"
            
            # بررسی روشنایی
            brightness = np.mean(gray)
            if brightness < 20 or brightness > 230:
                return False, "روشنایی تصویر خارج از محدوده مناسب است"
            
            return True, "تصویر معتبر"
            
        except Exception as e:
            return False, f"خطا در اعتبارسنجی: {str(e)}"
    
    def convert_to_base64(self, image_path: str) -> str:
        """تبدیل تصویر به base64"""
        try:
            with open(image_path, 'rb') as f:
                img_bytes = f.read()
                base64_str = base64.b64encode(img_bytes).decode('utf-8')
                return f"data:image/jpeg;base64,{base64_str}"
        except Exception as e:
            logger.error(f"خطا در تبدیل به base64: {e}")
            return ""
    
    def create_thumbnail(self, image_path: str, size: Tuple[int, int] = (200, 200)) -> np.ndarray:
        """ایجاد تصویر بندانگشتی"""
        img = cv2.imread(image_path)
        if img is None:
            return None
        
        thumbnail = cv2.resize(img, size)
        return thumbnail