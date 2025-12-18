"""
سرویس OpenAI
"""

import openai
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import tiktoken

logger = logging.getLogger(__name__)

class OpenAIService:
    """سرویس ارتباط با OpenAI API"""
    
    def __init__(self, api_key: str, model: str = "gpt-4o-mini"):
        """
        مقداردهی اولیه سرویس OpenAI
        
        Args:
            api_key: کلید API OpenAI
            model: مدل پیش‌فرض
        """
        self.api_key = api_key
        self.model = model
        self.encoding = tiktoken.encoding_for_model(model)
        
        if api_key:
            openai.api_key = api_key
        else:
            logger.warning("API Key OpenAI تنظیم نشده است")
    
    def chat_completion(self, 
                       messages: List[Dict[str, str]], 
                       temperature: float = 0.7,
                       max_tokens: int = 1000,
                       **kwargs) -> Dict[str, Any]:
        """
        ارسال درخواست چت به OpenAI
        
        Args:
            messages: لیست پیام‌ها
            temperature: دمای مدل
            max_tokens: حداکثر توکن خروجی
            **kwargs: پارامترهای اضافی
            
        Returns:
            Dict: پاسخ و اطلاعات اضافی
        """
        try:
            if not self.api_key:
                return {
                    'success': False,
                    'error': 'API Key تنظیم نشده است',
                    'response': 'سرویس در دسترس نیست'
                }
            
            # ارسال درخواست
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            # پردازش پاسخ
            ai_response = response.choices[0].message.content
            usage = response.usage
            
            return {
                'success': True,
                'response': ai_response,
                'usage': {
                    'prompt_tokens': usage.prompt_tokens,
                    'completion_tokens': usage.completion_tokens,
                    'total_tokens': usage.total_tokens,
                    'cost': self._calculate_cost(usage)
                },
                'model': self.model,
                'timestamp': datetime.now().isoformat()
            }
            
        except openai.error.AuthenticationError:
            logger.error("خطای احراز هویت OpenAI")
            return {
                'success': False,
                'error': 'AuthenticationError',
                'response': 'خطا در احراز هویت. لطفاً API Key را بررسی کنید.'
            }
        except openai.error.RateLimitError:
            logger.error("محدودیت نرخ OpenAI")
            return {
                'success': False,
                'error': 'RateLimitError',
                'response': 'تعداد درخواست‌ها از حد مجاز گذشته است. لطفاً چند لحظه صبر کنید.'
            }
        except openai.error.APIError as e:
            logger.error(f"خطای API OpenAI: {e}")
            return {
                'success': False,
                'error': 'APIError',
                'response': 'خطایی در سرویس هوش مصنوعی رخ داده است.'
            }
        except openai.error.Timeout:
            logger.error("تایم‌اوت OpenAI")
            return {
                'success': False,
                'error': 'Timeout',
                'response': 'زمان انتظار به پایان رسید. لطفاً مجدداً تلاش کنید.'
            }
        except Exception as e:
            logger.error(f"خطای غیرمنتظره در OpenAI: {e}")
            return {
                'success': False,
                'error': 'UnknownError',
                'response': 'خطای غیرمنتظره رخ داده است.'
            }
    
    def create_medical_chat(self, 
                           user_input: str,
                           system_prompt: Optional[str] = None,
                           conversation_history: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """
        ایجاد چت پزشکی
        
        Args:
            user_input: پیام کاربر
            system_prompt: پرامپت سیستم (اختیاری)
            conversation_history: تاریخچه مکالمه
            
        Returns:
            Dict: پاسخ و اطلاعات اضافی
        """
        # پرامپت سیستم پیش‌فرض
        if not system_prompt:
            system_prompt = """شما دکتر سایمکس، یک دستیار پزشکی هوش مصنوعی پیشرفته هستید.
            
            دستورالعمل‌ها:
            1. اطلاعات پزشکی دقیق و مبتنی بر شواهد ارائه دهید
            2. در صورت نیاز به موارد اورژانسی، کاربر را فوری به اورژانس ارجاع دهید
            3. هرگز تشخیص قطعی یا تجویز دارو ندهید
            4. به زبان فارسی واضح و ساده پاسخ دهید
            
            تخصص: پوست و مو، تشخیص اولیه، راهنمایی سلامت عمومی"""
        
        # آماده‌سازی پیام‌ها
        messages = [{"role": "system", "content": system_prompt}]
        
        # افزودن تاریخچه مکالمه
        if conversation_history:
            for msg in conversation_history[-10:]:  # آخرین 10 پیام
                if isinstance(msg, dict) and 'role' in msg and 'content' in msg:
                    messages.append(msg)
        
        # افزودن پیام کاربر جاری
        messages.append({"role": "user", "content": user_input})
        
        # ارسال درخواست
        return self.chat_completion(
            messages=messages,
            temperature=0.7,
            max_tokens=1000
        )
    
    def analyze_skin_image_description(self, description: str) -> Dict[str, Any]:
        """
        تحلیل توصیف تصویر پوست
        
        Args:
            description: توصیف ضایعه پوستی
            
        Returns:
            Dict: تحلیل و توصیه‌ها
        """
        system_prompt = """شما یک متخصص پوست هوش مصنوعی هستید. بر اساس توصیف کاربر از ضایعه پوستی، تحلیل اولیه ارائه دهید.

        قالب پاسخ:
        1. خلاصه تحلیل
        2. ویژگی‌های مهم ضایعه
        3. سطح نگرانی (کم، متوسط، بالا)
        4. اقدامات بعدی پیشنهادی
        5. زمان مراجعه به پزشک
        
        هشدار: هرگز تشخیص قطعی ندهید. فقط راهنمایی اولیه ارائه دهید."""
        
        user_prompt = f"""توصیف ضایعه پوستی: {description}

        لطفاً تحلیل اولیه ارائه دهید."""
        
        return self.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.6,
            max_tokens=800
        )
    
    def generate_medical_report(self, 
                               patient_info: Dict[str, Any],
                               diagnosis_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        تولید گزارش پزشکی
        
        Args:
            patient_info: اطلاعات بیمار
            diagnosis_data: داده‌های تشخیص
            
        Returns:
            Dict: گزارش پزشکی
        """
        system_prompt = """شما یک دستیار پزشکی هوش مصنوعی هستید که گزارش پزشکی تولید می‌کند.

        دستورالعمل‌ها:
        1. گزارش باید حرفه‌ای و ساختاریافته باشد
        2. از اصطلاحات پزشکی مناسب استفاده کنید
        3. اطلاعات را به وضوح ارائه دهید
        4. نکات مهم را برجسته کنید
        5. به زبان فارسی بنویسید
        
        قالب گزارش:
        - خلاصه
        - یافته‌ها
        - تحلیل
        - توصیه‌ها
        - پیگیری"""
        
        user_prompt = f"""لطفاً گزارش پزشکی زیر را تولید کنید:

        اطلاعات بیمار:
        {json.dumps(patient_info, ensure_ascii=False, indent=2)}

        داده‌های تشخیص:
        {json.dumps(diagnosis_data, ensure_ascii=False, indent=2)}"""
        
        return self.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.5,
            max_tokens=1500
        )
    
    def count_tokens(self, text: str) -> int:
        """شمردن تعداد توکن‌های متن"""
        try:
            return len(self.encoding.encode(text))
        except:
            # روش جایگزین تخمینی
            return len(text) // 4
    
    def _calculate_cost(self, usage) -> float:
        """محاسبه هزینه بر اساس استفاده"""
        # نرخ‌های تقریبی برای GPT-4o-mini (هر 1000 توکن)
        input_cost_per_1k = 0.00015  # $0.00015 per 1K input tokens
        output_cost_per_1k = 0.0006   # $0.0006 per 1K output tokens
        
        total_cost = (usage.prompt_tokens / 1000 * input_cost_per_1k) + \
                    (usage.completion_tokens / 1000 * output_cost_per_1k)
        
        return round(total_cost, 6)
    
    def get_available_models(self) -> List[str]:
        """دریافت لیست مدل‌های در دسترس"""
        return [
            "gpt-4o-mini",
            "gpt-4o",
            "gpt-4-turbo",
            "gpt-4",
            "gpt-3.5-turbo"
        ]
    
    def set_model(self, model_name: str):
        """تنظیم مدل"""
        if model_name in self.get_available_models():
            self.model = model_name
            self.encoding = tiktoken.encoding_for_model(model_name)
            logger.info(f"مدل به {model_name} تغییر یافت")
            return True
        else:
            logger.error(f"مدل {model_name} پشتیبانی نمی‌شود")
            return False