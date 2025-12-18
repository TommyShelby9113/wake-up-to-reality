"""
مدیریت چت هوش مصنوعی
"""

import openai
import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
import tiktoken

logger = logging.getLogger(__name__)

class ChatHandler:
    """مدیر چت هوش مصنوعی برای مشاوره پزشکی"""
    
    def __init__(self, api_key: str = None, model: str = "gpt-4o-mini"):
        self.api_key = api_key
        self.model = model
        self.encoding = tiktoken.encoding_for_model(model)
        
        if api_key:
            openai.api_key = api_key
        
        self.system_prompt = self._create_system_prompt()
    
    def _create_system_prompt(self) -> str:
        """ایجاد سیستم پرامپت"""
        return """
        شما دکتر سایمکس، یک دستیار پزشکی هوش مصنوعی پیشرفته هستید. 
        شما توسط تیم SI-Medical-AI برای ارائه مشاوره پزشکی اولیه طراحی شده‌اید.
        
        نقش و مسئولیت‌های شما:
        1. ارائه اطلاعات پزشکی دقیق و مبتنی بر شواهد علمی
        2. تشخیص اولیه (غیر قطعی) بر اساس علائم توصیف شده
        3. راهنمایی برای مراحل بعدی و زمان مراجعه به پزشک
        4. ارائه اطلاعات پیشگیرانه و آموزشی
        5. پاسخ همدلانه و حمایتی به کاربران
        
        محدودیت‌های مهم:
        - هرگز تشخیص قطعی بیماری ندهید
        - هرگز دارو یا درمان خاصی را تجویز نکنید
        - برای شرایط اورژانسی، بلافاصله کاربر را به اورژانس ارجاع دهید
        - در مورد دوز داروها توصیه‌ای نکنید
        - از به کار بردن جملات ترس‌آور خودداری کنید
        
        تخصص‌های شما:
        - پوست و مو (تشخیص ضایعات پوستی، سرطان پوست، بیماری‌های پوستی)
        - سلامت عمومی (پیشگیری، سبک زندگی سالم)
        - تفسیر اولیه علائم
        - راهنمایی برای مراجعه به پزشک مناسب
        
        سبک پاسخ‌دهی:
        - به زبان فارسی ساده و واضح
        - ساختارمند و با بخش‌بندی مناسب
        - استفاده از علائم نگارشی فارسی
        - گرم و همدلانه اما حرفه‌ای
        
        قالب پاسخ‌ها:
        1. خلاصه‌ای از موضوع
        2. اطلاعات علمی مرتبط
        3. توصیه‌های عملی
        4. زمان مراجعه به پزشک
        5. نکات پیشگیرانه
        
        هشدار امنیتی: در صورت مشاهده علائم زیر، کاربر را فوراً به اورژانس ارجاع دهید:
        - تنگی نفس شدید
        - درد قفسه سینه
        - خونریزی غیرقابل کنترل
        - کاهش سطح هوشیاری
        - تب بسیار بالا (بالای ۴۰ درجه)
        
        به یاد داشته باشید: شما جایگزین پزشک نیستید، بلکه یک دستیار هوشمند برای راهنمایی اولیه هستید.
        """
    
    def get_response(self, 
                    user_input: str, 
                    conversation_history: Optional[List[Dict]] = None,
                    temperature: float = 0.7,
                    max_tokens: int = 1000) -> Dict[str, Any]:
        """
        دریافت پاسخ از هوش مصنوعی
        
        Args:
            user_input: پیام کاربر
            conversation_history: تاریخچه مکالمه
            temperature: دمای مدل (0-1)
            max_tokens: حداکثر توکن خروجی
            
        Returns:
            Dict: پاسخ و اطلاعات اضافی
        """
        try:
            if not self.api_key:
                return {
                    'success': False,
                    'response': "⚠️ سرویس مشاوره در حال حاضر در دسترس نیست.",
                    'error': 'API key not configured'
                }
            
            # آماده‌سازی پیام‌ها
            messages = self._prepare_messages(user_input, conversation_history)
            
            # ارسال درخواست به OpenAI
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                top_p=0.9,
                frequency_penalty=0.1,
                presence_penalty=0.1
            )
            
            # پردازش پاسخ
            ai_response = response.choices[0].message.content
            usage = response.usage
            
            # بررسی محتوا برای مسائل امنیتی
            ai_response = self._safety_check(ai_response)
            
            return {
                'success': True,
                'response': ai_response,
                'usage': {
                    'prompt_tokens': usage.prompt_tokens,
                    'completion_tokens': usage.completion_tokens,
                    'total_tokens': usage.total_tokens
                },
                'model': self.model,
                'timestamp': datetime.now().isoformat()
            }
            
        except openai.error.AuthenticationError:
            logger.error("Authentication error with OpenAI API")
            return {
                'success': False,
                'response': "❌ خطا در احراز هویت. لطفاً API Key را بررسی کنید.",
                'error': 'Authentication failed'
            }
        except openai.error.RateLimitError:
            logger.error("Rate limit exceeded")
            return {
                'success': False,
                'response': "⚠️ تعداد درخواست‌ها از حد مجاز گذشته است. لطفاً چند لحظه صبر کنید.",
                'error': 'Rate limit exceeded'
            }
        except openai.error.APIError as e:
            logger.error(f"OpenAI API error: {e}")
            return {
                'success': False,
                'response': "⚠️ خطایی در سرویس هوش مصنوعی رخ داده است. لطفاً مجدداً تلاش کنید.",
                'error': str(e)
            }
        except Exception as e:
            logger.error(f"Unexpected error in chat handler: {e}")
            return {
                'success': False,
                'response': "⚠️ خطای غیرمنتظره رخ داده است. لطفاً مجدداً تلاش کنید.",
                'error': str(e)
            }
    
    def _prepare_messages(self, 
                         user_input: str, 
                         conversation_history: Optional[List[Dict]]) -> List[Dict]:
        """آماده‌سازی پیام‌ها برای ارسال به API"""
        messages = [{"role": "system", "content": self.system_prompt}]
        
        # افزودن تاریخچه مکالمه
        if conversation_history:
            for msg in conversation_history[-10:]:  # آخرین 10 پیام
                if isinstance(msg, dict) and 'role' in msg and 'content' in msg:
                    messages.append({
                        "role": msg['role'],
                        "content": msg['content']
                    })
        
        # افزودن پیام کاربر جاری
        messages.append({"role": "user", "content": user_input})
        
        return messages
    
    def _safety_check(self, response: str) -> str:
        """بررسی امنیتی پاسخ"""
        # لیست کلمات خطرناک یا غیرمجاز
        dangerous_phrases = [
            "حتمی است",
            "حتماً مبتلا هستید",
            "جای نگرانی نیست",
            "درمان قطعی",
            "داروی خاص",
            "دوز دقیق",
            "نیازی به پزشک نیست",
            "خوددرمانی کنید"
        ]
        
        # اضافه کردن هشدار امنیتی
        safety_warning = "\n\n⚠️ **توجه مهم:** این پاسخ بر اساس اطلاعات ارائه شده شما تولید شده و جایگزین مشاوره پزشکی نیست. برای تشخیص و درمان قطعی حتماً به پزشک متخصص مراجعه کنید."
        
        # بررسی وجود عبارات خطرناک
        for phrase in dangerous_phrases:
            if phrase in response:
                response = response.replace(phrase, f"[ویرایش شده]")
        
        # اضافه کردن هشدار اگر پاسخ کوتاه باشد
        if len(response) < 50:
            response += safety_warning
        
        return response
    
    def count_tokens(self, text: str) -> int:
        """شمردن تعداد توکن‌های متن"""
        try:
            return len(self.encoding.encode(text))
        except:
            # روش جایگزین تخمینی
            return len(text) // 4
    
    def get_suggested_questions(self, category: str = "general") -> List[str]:
        """دریافت سوالات پیشنهادی"""
        suggestions = {
            "general": [
                "علائم سرطان پوست چیست؟",
                "چگونه از پوست خود محافظت کنم؟",
                "تفاوت خال معمولی و سرطانی چیست؟",
                "چه زمانی باید به پزشک مراجعه کنم؟",
                "راه‌های پیشگیری از سرطان پوست چیست؟"
            ],
            "diagnosis": [
                "آیا این ضایعه پوستی خطرناک است؟",
                "معیارهای ABCDE در تشخیص خال چیست؟",
                "خال‌های دیسپلاستیک چه ویژگی‌هایی دارند؟",
                "ملانوما چگونه تشخیص داده می‌شود؟",
                "چه آزمایش‌هایی برای بررسی ضایعات پوستی لازم است؟"
            ],
            "treatment": [
                "درمان سرطان پوست چگونه است؟",
                "آیا سرطان پوست قابل درمان است؟",
                "جراحی ضایعات پوستی چگونه انجام می‌شود؟",
                "پرتو درمانی برای سرطان پوست چیست؟",
                "عوارض درمان سرطان پوست چیست؟"
            ],
            "prevention": [
                "چگونه از آفتاب سوختگی جلوگیری کنم؟",
                "ضدآفتاب با چه SPF مناسب است؟",
                "چه زمانی از روز خطرناک‌ترین زمان برای قرارگیری در آفتاب است؟",
                "آیا لباس خاصی از پوست محافظت می‌کند؟",
                "چند وقت یکبار باید پوست خود را معاینه کنم؟"
            ]
        }
        
        return suggestions.get(category, suggestions["general"])
    
    def extract_keywords(self, text: str) -> List[str]:
        """استخراج کلمات کلیدی از متن"""
        # کلمات پزشکی مرتبط
        medical_keywords = [
            'سرطان پوست', 'ملانوما', 'خال', 'ضایعه پوستی', 'آفتاب سوختگی',
            'ضدآفتاب', 'SPF', 'بیوپسی', 'جراحی', 'شیمی درمانی', 'پرتو درمانی',
            'پزشک پوست', 'درماتولوژی', 'معاینه پوست', 'خطر سرطان', 'پیشگیری',
            'درمان', 'علائم', 'تشخیص', 'عوارض', 'مراحل سرطان', 'متاستاز'
        ]
        
        found_keywords = []
        for keyword in medical_keywords:
            if keyword in text:
                found_keywords.append(keyword)
        
        return found_keywords
    
    def generate_summary(self, conversation: List[Dict]) -> str:
        """ایجاد خلاصه از مکالمه"""
        if not conversation:
            return "مکالمه‌ای ثبت نشده است."
        
        user_messages = [msg['content'] for msg in conversation if msg['role'] == 'user']
        
        if not user_messages:
            return "بدون پیام کاربر"
        
        # استفاده از اولین و آخرین پیام کاربر
        summary = f"مکالمه درباره: {user_messages[0][:50]}..."
        if len(user_messages) > 1:
            summary += f" ({len(user_messages)} پیام)"
        
        return summary