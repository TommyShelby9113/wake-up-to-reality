"""
تولید گزارش PDF
"""

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_JUSTIFY
from datetime import datetime
import json
import os
import logging
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)

class ReportGenerator:
    """کلاس تولید گزارش‌های پزشکی PDF"""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_fonts()
        self._setup_custom_styles()
    
    def _setup_fonts(self):
        """تنظیم فونت فارسی"""
        try:
            # مسیر فونت‌های فارسی (در صورت وجود)
            font_paths = [
                'app/static/fonts/Vazirmatn-Regular.ttf',
                'app/static/fonts/Vazirmatn-Bold.ttf',
                '/usr/share/fonts/truetype/farsi/Vazir.ttf'
            ]
            
            for font_path in font_paths:
                if os.path.exists(font_path):
                    pdfmetrics.registerFont(TTFont('Vazir', font_path))
                    pdfmetrics.registerFont(TTFont('Vazir-Bold', font_path))
                    return
            
            # اگر فونت فارسی پیدا نشد، از فونت پیش‌فرض استفاده کن
            logger.warning("فونت فارسی یافت نشد. از فونت پیش‌فرض استفاده می‌شود.")
            
        except Exception as e:
            logger.error(f"خطا در تنظیم فونت: {e}")
    
    def _setup_custom_styles(self):
        """تنظیم استایل‌های سفارشی"""
        # استایل عنوان فارسی
        self.farsi_title = ParagraphStyle(
            'FarsiTitle',
            parent=self.styles['Title'],
            fontName='Vazir-Bold' if 'Vazir-Bold' in pdfmetrics.getRegisteredFontNames() else 'Helvetica-Bold',
            fontSize=24,
            alignment=TA_CENTER,
            spaceAfter=30,
            textColor=colors.HexColor('#0f3d3e')
        )
        
        # استایل زیرعنوان فارسی
        self.farsi_heading1 = ParagraphStyle(
            'FarsiHeading1',
            parent=self.styles['Heading1'],
            fontName='Vazir-Bold' if 'Vazir-Bold' in pdfmetrics.getRegisteredFontNames() else 'Helvetica-Bold',
            fontSize=18,
            alignment=TA_RIGHT,
            spaceAfter=15,
            textColor=colors.HexColor('#1f7a6e')
        )
        
        # استایل متن عادی فارسی
        self.farsi_normal = ParagraphStyle(
            'FarsiNormal',
            parent=self.styles['Normal'],
            fontName='Vazir' if 'Vazir' in pdfmetrics.getRegisteredFontNames() else 'Helvetica',
            fontSize=12,
            alignment=TA_RIGHT,
            spaceAfter=10,
            textColor=colors.black,
            wordWrap='RTL'
        )
        
        # استایل متن کوچک فارسی
        self.farsi_small = ParagraphStyle(
            'FarsiSmall',
            parent=self.styles['Normal'],
            fontName='Vazir' if 'Vazir' in pdfmetrics.getRegisteredFontNames() else 'Helvetica',
            fontSize=10,
            alignment=TA_RIGHT,
            spaceAfter=5,
            textColor=colors.gray
        )
        
        # استایل هشدار
        self.farsi_warning = ParagraphStyle(
            'FarsiWarning',
            parent=self.styles['Normal'],
            fontName='Vazir-Bold' if 'Vazir-Bold' in pdfmetrics.getRegisteredFontNames() else 'Helvetica-Bold',
            fontSize=12,
            alignment=TA_RIGHT,
            spaceAfter=10,
            textColor=colors.red,
            backColor=colors.HexColor('#ffe6e6'),
            borderPadding=10,
            borderWidth=1,
            borderColor=colors.red
        )
    
    def generate_prediction_report(self, 
                                  data: Dict[str, Any], 
                                  output_path: str) -> bool:
        """
        تولید گزارش تشخیص سرطان پوست
        
        Args:
            data: داده‌های پیش‌بینی
            output_path: مسیر ذخیره فایل PDF
            
        Returns:
            bool: موفقیت آمیز بودن
        """
        try:
            # ایجاد داکیومنت
            doc = SimpleDocTemplate(
                output_path,
                pagesize=A4,
                rightMargin=2*cm,
                leftMargin=2*cm,
                topMargin=2*cm,
                bottomMargin=2*cm
            )
            
            story = []
            
            # هدر گزارش
            story.extend(self._create_header(data))
            
            # اطلاعات بیمار
            story.extend(self._create_patient_info(data))
            
            # نتایج تشخیص
            story.extend(self._create_diagnosis_results(data))
            
            # تصویر ضایعه
            story.extend(self._create_image_section(data))
            
            # توصیه‌ها
            story.extend(self._create_recommendations(data))
            
            # هشدارها
            story.extend(self._create_warnings(data))
            
            # فوتر
            story.extend(self._create_footer())
            
            # ساخت PDF
            doc.build(story)
            
            logger.info(f"گزارش با موفقیت در {output_path} ذخیره شد")
            return True
            
        except Exception as e:
            logger.error(f"خطا در تولید گزارش: {e}")
            return False
    
    def _create_header(self, data: Dict[str, Any]) -> List:
        """ایجاد هدر گزارش"""
        elements = []
        
        # عنوان گزارش
        title = Paragraph("<b>گزارش پزشکی SI-Medical-AI</b>", self.farsi_title)
        elements.append(title)
        elements.append(Spacer(1, 20))
        
        # زیرعنوان
        subtitle = Paragraph(
            "<b>تشخیص هوشمند سرطان پوست با استفاده از هوش مصنوعی</b>",
            self.farsi_heading1
        )
        elements.append(subtitle)
        elements.append(Spacer(1, 15))
        
        # اطلاعات گزارش
        report_info = [
            f"<b>شماره گزارش:</b> {data.get('report_id', 'N/A')}",
            f"<b>تاریخ تولید:</b> {data.get('report_date', datetime.now().strftime('%Y/%m/%d %H:%M'))}",
            f"<b>نسخه سیستم:</b> 3.0.0",
            f"<b>نوع گزارش:</b> تشخیص اولیه سرطان پوست"
        ]
        
        for info in report_info:
            elements.append(Paragraph(info, self.farsi_small))
        
        elements.append(Spacer(1, 25))
        
        return elements
    
    def _create_patient_info(self, data: Dict[str, Any]) -> List:
        """ایجاد بخش اطلاعات بیمار"""
        elements = []
        
        # عنوان بخش
        section_title = Paragraph("<b>اطلاعات بیمار</b>", self.farsi_heading1)
        elements.append(section_title)
        elements.append(Spacer(1, 10))
        
        # اطلاعات بیمار
        patient_data = data.get('patient_info', {})
        
        info_table_data = [
            ['<b>نام:</b>', patient_data.get('full_name', 'نامشخص')],
            ['<b>سن:</b>', patient_data.get('age', 'نامشخص')],
            ['<b>جنسیت:</b>', patient_data.get('gender', 'نامشخص')],
            ['<b>گروه خونی:</b>', patient_data.get('blood_type', 'نامشخص')],
            ['<b>تاریخ ارزیابی:</b>', data.get('evaluation_date', datetime.now().strftime('%Y/%m/%d'))],
            ['<b>منطقه پوست:</b>', data.get('skin_area', 'نامشخص')],
        ]
        
        # ایجاد جدول
        table = Table(info_table_data, colWidths=[4*cm, 10*cm])
        table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Vazir' if 'Vazir' in pdfmetrics.getRegisteredFontNames() else 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f0f0f0')),
            ('PADDING', (0, 0), (-1, -1), 8),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 20))
        
        return elements
    
    def _create_diagnosis_results(self, data: Dict[str, Any]) -> List:
        """ایجاد بخش نتایج تشخیص"""
        elements = []
        
        # عنوان بخش
        section_title = Paragraph("<b>نتایج تحلیل هوش مصنوعی</b>", self.farsi_heading1)
        elements.append(section_title)
        elements.append(Spacer(1, 10))
        
        prediction = data.get('prediction', {})
        
        # تشخیص و سطح اطمینان
        diagnosis_data = [
            ['<b>تشخیص اولیه:</b>', f"<font color='{'red' if prediction.get('diagnosis') == 'مشکوک به سرطان پوست' else 'green'}'>{prediction.get('diagnosis', 'نامشخص')}</font>"],
            ['<b>درصد اطمینان مدل:</b>', f"{prediction.get('confidence', 0)}%"],
            ['<b>سطح خطر:</b>', self._get_risk_level_text(prediction.get('risk_level', 'نامشخص'))],
            ['<b>زمان تحلیل:</b>', f"{data.get('processing_time', 0)} ثانیه"],
            ['<b>مدل استفاده شده:</b>', data.get('model_version', 'CNN v2.0')],
        ]
        
        # ایجاد جدول
        table = Table(diagnosis_data, colWidths=[5*cm, 9*cm])
        table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), 'Vazir' if 'Vazir' in pdfmetrics.getRegisteredFontNames() else 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#f0f0f0')),
            ('PADDING', (0, 0), (-1, -1), 8),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 15))
        
        # نوار درصد اطمینان
        confidence = prediction.get('confidence', 0)
        confidence_text = Paragraph(
            f"<b>سطح اطمینان تشخیص:</b> {confidence}%",
            self.farsi_normal
        )
        elements.append(confidence_text)
        
        # توضیح در مورد سطح خطر
        risk_explanation = self._get_risk_explanation(prediction.get('risk_level'))
        if risk_explanation:
            elements.append(Spacer(1, 10))
            elements.append(Paragraph(risk_explanation, self.farsi_small))
        
        elements.append(Spacer(1, 20))
        
        return elements
    
    def _create_image_section(self, data: Dict[str, Any]) -> List:
        """ایجاد بخش تصویر"""
        elements = []
        
        # عنوان بخش
        section_title = Paragraph("<b>تصویر ضایعه پوستی</b>", self.farsi_heading1)
        elements.append(section_title)
        elements.append(Spacer(1, 10))
        
        image_path = data.get('image_path')
        
        if image_path and os.path.exists(image_path):
            try:
                # افزودن تصویر (با اندازه محدود)
                img = Image(image_path, width=10*cm, height=8*cm)
                img.hAlign = 'CENTER'
                elements.append(img)
                elements.append(Spacer(1, 10))
                
                # اطلاعات تصویر
                img_info = [
                    f"<b>نام فایل:</b> {os.path.basename(image_path)}",
                    f"<b>تاریخ ثبت:</b> {datetime.fromtimestamp(os.path.getctime(image_path)).strftime('%Y/%m/%d %H:%M')}",
                    f"<b>منطقه بدن:</b> {data.get('body_area', 'نامشخص')}"
                ]
                
                for info in img_info:
                    elements.append(Paragraph(info, self.farsi_small))
                
            except Exception as e:
                logger.error(f"خطا در افزودن تصویر: {e}")
                elements.append(Paragraph("<i>تصویر در دسترس نیست</i>", self.farsi_small))
        else:
            elements.append(Paragraph("<i>تصویری برای نمایش وجود ندارد</i>", self.farsi_small))
        
        elements.append(Spacer(1, 20))
        
        return elements
    
    def _create_recommendations(self, data: Dict[str, Any]) -> List:
        """ایجاد بخش توصیه‌ها"""
        elements = []
        
        # عنوان بخش
        section_title = Paragraph("<b>توصیه‌های پزشکی</b>", self.farsi_heading1)
        elements.append(section_title)
        elements.append(Spacer(1, 10))
        
        recommendations = data.get('recommendations', [])
        
        if recommendations:
            for i, rec in enumerate(recommendations, 1):
                elements.append(Paragraph(f"{i}. {rec}", self.farsi_normal))
        else:
            # توصیه‌های پیش‌فرض
            default_recs = [
                "در اسرع وقت به متخصص پوست مراجعه کنید",
                "از قرار گرفتن در معرض آفتاب مستقیم خودداری کنید",
                "از ضدآفتاب با SPF 30 یا بالاتر استفاده کنید",
                "تغییرات پوستی را به دقت زیر نظر بگیرید",
                "در صورت هرگونه تغییر در رنگ، اندازه یا شکل ضایعه، فوراً پزشک را مطلع کنید"
            ]
            
            for i, rec in enumerate(default_recs, 1):
                elements.append(Paragraph(f"{i}. {rec}", self.farsi_normal))
        
        elements.append(Spacer(1, 20))
        
        return elements
    
    def _create_warnings(self, data: Dict[str, Any]) -> List:
        """ایجاد بخش هشدارها"""
        elements = []
        
        prediction = data.get('prediction', {})
        risk_level = prediction.get('risk_level', 'نامشخص')
        
        if risk_level in ['بالا', 'high']:
            # عنوان بخش هشدار
            warning_title = Paragraph("<b>⚠️ هشدار مهم</b>", self.farsi_heading1)
            elements.append(warning_title)
            elements.append(Spacer(1, 10))
            
            # متن هشدار
            warnings = [
                "تشخیص سیستم نشان‌دهنده احتمال بالای سرطان پوست است",
                "این گزارش جایگزین معاینه پزشک متخصص نمی‌شود",
                "لطفاً در اولین فرصت ممکن به پزشک متخصص پوست مراجعه کنید",
                "در صورت مشاهده علائم زیر فوراً به اورژانس مراجعه کنید:",
                "  - رشد سریع ضایعه",
                "  - خونریزی یا ترشح از ضایعه",
                "  - تغییر رنگ ناگهانی",
                "  - درد یا خارش شدید"
            ]
            
            for warning in warnings:
                elements.append(Paragraph(warning, self.farsi_warning))
            
            elements.append(Spacer(1, 20))
        
        return elements
    
    def _create_footer(self) -> List:
        """ایجاد فوتر گزارش"""
        elements = []
        
        # خط جداکننده
        elements.append(Spacer(1, 30))
        
        # اطلاعات شرکت
        company_info = [
            "<b>SI-Medical-AI - سامانه هوش مصنوعی پزشکی</b>",
            "تلفن پشتیبانی: ۰۲۱-۱۲۳۴۵۶۷۸",
            "ایمیل: support@si-medical-ai.com",
            "وبسایت: https://si-medical-ai.com",
            "آدرس: تهران، ایران"
        ]
        
        for info in company_info:
            elements.append(Paragraph(info, self.farsi_small))
        
        elements.append(Spacer(1, 10))
        
        # هشدارهای کلی
        general_warnings = [
            "<i>این گزارش توسط سیستم هوش مصنوعی تولید شده و تنها برای راهنمایی اولیه است.</i>",
            "<i>تشخیص و درمان نهایی باید توسط پزشک متخصص انجام شود.</i>",
            "<i>سیستم SI-Medical-AI مسئولیتی در قبال تصمیمات پزشکی بر اساس این گزارش ندارد.</i>"
        ]
        
        for warning in general_warnings:
            elements.append(Paragraph(warning, self.farsi_small))
        
        return elements
    
    def _get_risk_level_text(self, risk_level: str) -> str:
        """دریافت متن سطح خطر"""
        risk_colors = {
            'بالا': ('قرمز', '🔴'),
            'high': ('قرمز', '🔴'),
            'متوسط': ('نارنجی', '🟠'),
            'medium': ('نارنجی', '🟠'),
            'پایین': ('سبز', '🟢'),
            'low': ('سبز', '🟢'),
            'بسیار پایین': ('آبی', '🔵'),
            'very low': ('آبی', '🔵')
        }
        
        color, emoji = risk_colors.get(risk_level.lower(), ('خاکستری', '⚪'))
        return f"{emoji} {risk_level} ({color})"
    
    def _get_risk_explanation(self, risk_level: str) -> str:
        """دریافت توضیح برای سطح خطر"""
        explanations = {
            'بالا': "این سطح نشان‌دهنده احتمال بالای سرطان پوست است. مراجعه فوری به پزشک ضروری است.",
            'high': "This level indicates a high probability of skin cancer. Immediate medical attention is required.",
            'متوسط': "این سطح نشان‌دهنده احتمال متوسط سرطان پوست است. مراجعه به پزشک در اسرع وقت توصیه می‌شود.",
            'medium': "This level indicates a medium probability of skin cancer. Medical consultation is recommended as soon as possible.",
            'پایین': "این سطح نشان‌دهنده احتمال پایین سرطان پوست است. معاینه دوره‌ای توسط پزشک توصیه می‌شود.",
            'low': "This level indicates a low probability of skin cancer. Regular check-ups are recommended.",
            'بسیار پایین': "این سطح نشان‌دهنده احتمال بسیار پایین سرطان پوست است. ادامه مراقبت‌های معمول پوستی کافی است.",
            'very low': "This level indicates a very low probability of skin cancer. Continue with regular skin care."
        }
        
        return explanations.get(risk_level.lower(), "")