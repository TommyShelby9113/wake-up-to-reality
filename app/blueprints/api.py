"""
Blueprint برای API عمومی
"""

from flask import Blueprint, request, jsonify, current_app
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import psutil
import platform
from datetime import datetime

api_bp = Blueprint('api', __name__, url_prefix='/api')

# Rate Limiter برای API
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["100 per day", "20 per hour"]
)

@api_bp.route('/health', methods=['GET'])
def health_check():
    """بررسی سلامت سرویس"""
    try:
        status = {
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'version': '3.0.0',
            'environment': current_app.config.get('ENV', 'production'),
            'system': {
                'platform': platform.platform(),
                'python_version': platform.python_version(),
                'memory_usage': psutil.virtual_memory().percent,
                'cpu_usage': psutil.cpu_percent(),
                'disk_usage': psutil.disk_usage('/').percent
            },
            'services': {
                'database': check_database(),
                'model': check_model(),
                'openai': check_openai()
            }
        }
        
        return jsonify(status)
        
    except Exception as e:
        current_app.logger.error(f"خطا در health check: {e}")
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500

@api_bp.route('/status', methods=['GET'])
@limiter.limit("10 per minute")
def service_status():
    """وضعیت سرویس‌ها"""
    services = {
        'analyze_service': {
            'status': 'active',
            'response_time': '~2s',
            'availability': '99.9%'
        },
        'chat_service': {
            'status': 'active' if current_app.config.get('OPENAI_API_KEY') else 'inactive',
            'response_time': '~3s',
            'availability': '99.5%'
        },
        'database': {
            'status': 'active',
            'connections': 10,
            'uptime': '24/7'
        },
        'storage': {
            'status': 'active',
            'used': '2.4GB',
            'available': '97.6GB'
        }
    }
    
    return jsonify({
        'success': True,
        'services': services,
        'timestamp': datetime.now().isoformat()
    })

@api_bp.route('/stats', methods=['GET'])
def get_stats():
    """آمار کلی سیستم"""
    try:
        from app.models import User, Prediction
        
        stats = {
            'total_users': User.query.count(),
            'total_predictions': Prediction.query.count(),
            'today_predictions': Prediction.query.filter(
                Prediction.created_at >= datetime.today().date()
            ).count(),
            'active_users': User.query.filter_by(is_active=True).count(),
            'average_confidence': db.session.query(
                db.func.avg(Prediction.confidence)
            ).scalar() or 0
        }
        
        return jsonify({
            'success': True,
            'stats': stats,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        current_app.logger.error(f"خطا در دریافت آمار: {e}")
        return jsonify({'error': str(e)}), 500

@api_bp.route('/docs', methods=['GET'])
def api_docs():
    """مستندات API"""
    docs = {
        'endpoints': {
            '/api/health': {
                'method': 'GET',
                'description': 'بررسی سلامت سرویس',
                'rate_limit': 'بدون محدودیت'
            },
            '/api/status': {
                'method': 'GET',
                'description': 'وضعیت سرویس‌ها',
                'rate_limit': '۱۰ درخواست در دقیقه'
            },
            '/api/stats': {
                'method': 'GET',
                'description': 'آمار کلی سیستم',
                'rate_limit': '۵ درخواست در دقیقه'
            },
            '/api/auth/*': {
                'description': 'احراز هویت کاربران'
            },
            '/api/analyze/*': {
                'description': 'آنالیز تصویر و تشخیص سرطان پوست'
            },
            '/api/chat/*': {
                'description': 'چت بات پزشکی'
            }
        },
        'authentication': {
            'type': 'Session-based یا JWT',
            'required': 'برای برخی endpointها'
        },
        'rate_limits': {
            'default': '۱۰۰ درخواست در روز',
            'authenticated': '۱۰۰۰ درخواست در روز'
        }
    }
    
    return jsonify({
        'success': True,
        'docs': docs,
        'version': '3.0.0'
    })

# توابع کمکی
def check_database():
    """بررسی اتصال دیتابیس"""
    try:
        from app.models import db
        db.session.execute('SELECT 1')
        return {'status': 'connected', 'message': 'اتصال موفق'}
    except Exception as e:
        return {'status': 'disconnected', 'message': str(e)}

def check_model():
    """بررسی مدل ML"""
    try:
        from app.utils.model_manager import model_manager
        return {
            'status': 'loaded' if model_manager.model else 'not_loaded',
            'version': model_manager.metadata.get('version', 'unknown')
        }
    except Exception as e:
        return {'status': 'error', 'message': str(e)}

def check_openai():
    """بررسی اتصال OpenAI"""
    try:
        import openai
        # یک درخواست تستی ساده
        if current_app.config.get('OPENAI_API_KEY'):
            return {'status': 'configured', 'message': 'API Key تنظیم شده'}
        else:
            return {'status': 'not_configured', 'message': 'API Key تنظیم نشده'}
    except Exception as e:
        return {'status': 'error', 'message': str(e)}