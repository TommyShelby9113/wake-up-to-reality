"""
سرویس ذخیره‌سازی فایل
"""

import os
import shutil
from datetime import datetime
from typing import Optional, Tuple, List
import logging
from werkzeug.utils import secure_filename

logger = logging.getLogger(__name__)

class StorageService:
    """سرویس مدیریت ذخیره‌سازی فایل‌ها"""
    
    def __init__(self, base_path: str = 'app/static'):
        """
        مقداردهی اولیه سرویس ذخیره‌سازی
        
        Args:
            base_path: مسیر پایه ذخیره‌سازی
        """
        self.base_path = base_path
        self.ensure_directories()
    
    def ensure_directories(self):
        """ایجاد پوشه‌های لازم"""
        directories = [
            'uploads',
            'reports',
            'backups',
            'temp'
        ]
        
        for directory in directories:
            path = os.path.join(self.base_path, directory)
            os.makedirs(path, exist_ok=True)
            logger.debug(f"پوشه {path} ایجاد/بررسی شد")
    
    def save_file(self, 
                 file, 
                 subdirectory: str = 'uploads',
                 filename: Optional[str] = None) -> Tuple[bool, str, str]:
        """
        ذخیره فایل
        
        Args:
            file: فایل آپلود شده
            subdirectory: زیرپوشه
            filename: نام فایل (اختیاری)
            
        Returns:
            Tuple: (موفقیت، مسیر فایل، پیام)
        """
        try:
            if not file:
                return False, "", "فایلی ارسال نشده است"
            
            # ایجاد نام فایل امن
            if filename:
                safe_filename = secure_filename(filename)
            else:
                original_filename = file.filename if hasattr(file, 'filename') else 'file'
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                safe_filename = secure_filename(f"{timestamp}_{original_filename}")
            
            # مسیر کامل
            directory = os.path.join(self.base_path, subdirectory)
            filepath = os.path.join(directory, safe_filename)
            
            # ذخیره فایل
            file.save(filepath)
            
            logger.info(f"فایل در {filepath} ذخیره شد")
            
            # مسیر نسبی برای دسترسی از وب
            relative_path = os.path.join(subdirectory, safe_filename)
            
            return True, relative_path, "فایل با موفقیت ذخیره شد"
            
        except Exception as e:
            logger.error(f"خطا در ذخیره فایل: {e}")
            return False, "", f"خطا در ذخیره فایل: {str(e)}"
    
    def get_file_path(self, relative_path: str) -> Optional[str]:
        """
        دریافت مسیر کامل فایل
        
        Args:
            relative_path: مسیر نسبی فایل
            
        Returns:
            Optional[str]: مسیر کامل یا None
        """
        full_path = os.path.join(self.base_path, relative_path)
        
        if os.path.exists(full_path):
            return full_path
        else:
            logger.warning(f"فایل یافت نشد: {full_path}")
            return None
    
    def delete_file(self, relative_path: str) -> Tuple[bool, str]:
        """
        حذف فایل
        
        Args:
            relative_path: مسیر نسبی فایل
            
        Returns:
            Tuple: (موفقیت، پیام)
        """
        try:
            full_path = os.path.join(self.base_path, relative_path)
            
            if os.path.exists(full_path):
                os.remove(full_path)
                logger.info(f"فایل {full_path} حذف شد")
                return True, "فایل با موفقیت حذف شد"
            else:
                return False, "فایل یافت نشد"
                
        except Exception as e:
            logger.error(f"خطا در حذف فایل: {e}")
            return False, f"خطا در حذف فایل: {str(e)}"
    
    def list_files(self, 
                  subdirectory: str = 'uploads',
                  extension: Optional[str] = None) -> List[dict]:
        """
        لیست فایل‌های موجود
        
        Args:
            subdirectory: زیرپوشه
            extension: فیلتر پسوند
            
        Returns:
            List[dict]: لیست اطلاعات فایل‌ها
        """
        directory = os.path.join(self.base_path, subdirectory)
        
        if not os.path.exists(directory):
            return []
        
        files = []
        
        for filename in os.listdir(directory):
            filepath = os.path.join(directory, filename)
            
            if os.path.isfile(filepath):
                # فیلتر بر اساس پسوند
                if extension and not filename.lower().endswith(extension.lower()):
                    continue
                
                stat = os.stat(filepath)
                
                files.append({
                    'name': filename,
                    'path': os.path.join(subdirectory, filename),
                    'size': stat.st_size,
                    'created': datetime.fromtimestamp(stat.st_ctime),
                    'modified': datetime.fromtimestamp(stat.st_mtime),
                    'type': self._get_file_type(filename)
                })
        
        # مرتب‌سازی بر اساس تاریخ ایجاد
        files.sort(key=lambda x: x['created'], reverse=True)
        
        return files
    
    def _get_file_type(self, filename: str) -> str:
        """دریافت نوع فایل"""
        extension = os.path.splitext(filename)[1].lower()
        
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp']
        document_extensions = ['.pdf', '.doc', '.docx', '.txt', '.rtf']
        report_extensions = ['.pdf', '.html', '.csv']
        
        if extension in image_extensions:
            return 'image'
        elif extension in document_extensions:
            return 'document'
        elif extension in report_extensions:
            return 'report'
        else:
            return 'other'
    
    def get_file_info(self, relative_path: str) -> Optional[dict]:
        """
        دریافت اطلاعات فایل
        
        Args:
            relative_path: مسیر نسبی فایل
            
        Returns:
            Optional[dict]: اطلاعات فایل یا None
        """
        full_path = os.path.join(self.base_path, relative_path)
        
        if not os.path.exists(full_path):
            return None
        
        try:
            stat = os.stat(full_path)
            filename = os.path.basename(full_path)
            
            return {
                'name': filename,
                'path': relative_path,
                'size': stat.st_size,
                'size_human': self._human_readable_size(stat.st_size),
                'created': datetime.fromtimestamp(stat.st_ctime),
                'modified': datetime.fromtimestamp(stat.st_mtime),
                'type': self._get_file_type(filename),
                'extension': os.path.splitext(filename)[1].lower()
            }
            
        except Exception as e:
            logger.error(f"خطا در دریافت اطلاعات فایل: {e}")
            return None
    
    def _human_readable_size(self, size_bytes: int) -> str:
        """تبدیل اندازه به فرمت قابل خواندن"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} PB"
    
    def create_backup(self, 
                     source_subdirectory: str,
                     backup_name: Optional[str] = None) -> Tuple[bool, str]:
        """
        ایجاد بک‌آپ از پوشه
        
        Args:
            source_subdirectory: پوشه مبدأ
            backup_name: نام بک‌آپ
            
        Returns:
            Tuple: (موفقیت، پیام)
        """
        try:
            source_path = os.path.join(self.base_path, source_subdirectory)
            
            if not os.path.exists(source_path):
                return False, "پوشه مبدأ یافت نشد"
            
            # نام بک‌آپ
            if not backup_name:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                backup_name = f"{source_subdirectory}_{timestamp}"
            
            # مسیر بک‌آپ
            backup_path = os.path.join(self.base_path, 'backups', backup_name)
            
            # کپی پوشه
            if os.path.exists(backup_path):
                shutil.rmtree(backup_path)
            
            shutil.copytree(source_path, backup_path)
            
            logger.info(f"بک‌آپ از {source_path} به {backup_path} ایجاد شد")
            
            return True, f"بک‌آپ با موفقیت ایجاد شد: {backup_name}"
            
        except Exception as e:
            logger.error(f"خطا در ایجاد بک‌آپ: {e}")
            return False, f"خطا در ایجاد بک‌آپ: {str(e)}"
    
    def cleanup_old_files(self, 
                         subdirectory: str,
                         days_old: int = 30) -> Tuple[int, str]:
        """
        پاکسازی فایل‌های قدیمی
        
        Args:
            subdirectory: زیرپوشه
            days_old: سن فایل‌ها بر حسب روز
            
        Returns:
            Tuple: (تعداد فایل‌های حذف شده، پیام)
        """
        try:
            directory = os.path.join(self.base_path, subdirectory)
            
            if not os.path.exists(directory):
                return 0, "پوشه یافت نشد"
            
            deleted_count = 0
            current_time = datetime.now()
            cutoff_time = current_time.timestamp() - (days_old * 24 * 60 * 60)
            
            for filename in os.listdir(directory):
                filepath = os.path.join(directory, filename)
                
                if os.path.isfile(filepath):
                    file_mtime = os.path.getmtime(filepath)
                    
                    if file_mtime < cutoff_time:
                        try:
                            os.remove(filepath)
                            deleted_count += 1
                            logger.debug(f"فایل قدیمی حذف شد: {filepath}")
                        except Exception as e:
                            logger.warning(f"خطا در حذف فایل {filepath}: {e}")
            
            message = f"{deleted_count} فایل قدیمی حذف شد"
            logger.info(message)
            
            return deleted_count, message
            
        except Exception as e:
            logger.error(f"خطا در پاکسازی فایل‌های قدیمی: {e}")
            return 0, f"خطا در پاکسازی: {str(e)}"
    
    def get_storage_usage(self) -> dict:
        """دریافت میزان استفاده از فضای ذخیره‌سازی"""
        try:
            total_size = 0
            breakdown = {}
            
            for subdirectory in ['uploads', 'reports', 'backups']:
                directory = os.path.join(self.base_path, subdirectory)
                
                if os.path.exists(directory):
                    dir_size = 0
                    for dirpath, dirnames, filenames in os.walk(directory):
                        for filename in filenames:
                            filepath = os.path.join(dirpath, filename)
                            dir_size += os.path.getsize(filepath)
                    
                    total_size += dir_size
                    breakdown[subdirectory] = {
                        'size': dir_size,
                        'size_human': self._human_readable_size(dir_size),
                        'files_count': len([f for f in os.listdir(directory) 
                                          if os.path.isfile(os.path.join(directory, f))])
                    }
            
            return {
                'total_size': total_size,
                'total_size_human': self._human_readable_size(total_size),
                'breakdown': breakdown,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"خطا در محاسبه استفاده از فضای ذخیره‌سازی: {e}")
            return {
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }