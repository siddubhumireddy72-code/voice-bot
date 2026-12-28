"""Main Flask Application for Voice Bot"""
import hmac
import logging
import os
from functools import wraps
from secrets import token_urlsafe
from urllib.parse import urlsplit

from flask import Flask, abort, flash, jsonify, redirect, render_template, request, session, url_for

from config import config
from database.db import init_db
from database.models import db

# Initialize Flask app
app = Flask(__name__)
config_name = os.getenv('FLASK_ENV', 'development')
if config_name not in config:
    raise RuntimeError(f"Unsupported FLASK_ENV: {config_name}")
app.config.from_object(config[config_name])

if not app.config['TESTING']:
    missing_settings = [
        setting for setting in ('SECRET_KEY', 'ADMIN_USERNAME', 'ADMIN_PASSWORD')
        if not app.config.get(setting)
    ]
    if missing_settings:
        raise RuntimeError(
            'Set the following required environment variables before starting: '
            + ', '.join(missing_settings)
        )
    if len(app.config['SECRET_KEY']) < 32:
        raise RuntimeError('FLASK_SECRET_KEY must be at least 32 characters long')
    if len(app.config['ADMIN_PASSWORD']) < 12:
        raise RuntimeError('ADMIN_PASSWORD must be at least 12 characters long')

# Initialize extensions
db.init_app(app)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize database
with app.app_context():
    init_db()


def _csrf_token():
    if '_csrf_token' not in session:
        session['_csrf_token'] = token_urlsafe(32)
    return session['_csrf_token']


def _valid_csrf_token():
    supplied = request.form.get('csrf_token') or request.headers.get('X-CSRF-Token')
    expected = session.get('_csrf_token', '')
    return bool(
        supplied
        and expected
        and hmac.compare_digest(supplied.encode('utf-8'), expected.encode('utf-8'))
    )


def login_required(view):
    """Protect dashboard and private API routes with the admin session."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get('authenticated'):
            if request.path.startswith('/api/'):
                return jsonify({'status': 'error', 'message': 'Authentication required'}), 401
            return redirect(url_for('login', next=request.path))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_template_helpers():
    return {'csrf_token': _csrf_token}


@app.before_request
def protect_state_changing_requests():
    if request.method in {'POST', 'PUT', 'PATCH', 'DELETE'}:
        if request.endpoint == 'process_speech' and not session.get('authenticated'):
            return None
        if request.endpoint in {'login', 'logout', 'process_speech'} and not _valid_csrf_token():
            if request.endpoint == 'process_speech':
                return jsonify({'status': 'error', 'message': 'Invalid CSRF token'}), 400
            abort(400, description='Invalid CSRF token')


@app.after_request
def set_security_headers(response):
    response.headers.setdefault('X-Content-Type-Options', 'nosniff')
    response.headers.setdefault('X-Frame-Options', 'DENY')
    response.headers.setdefault('Referrer-Policy', 'strict-origin-when-cross-origin')
    response.headers.setdefault('Cache-Control', 'no-store')
    if request.is_secure:
        response.headers.setdefault('Strict-Transport-Security', 'max-age=31536000; includeSubDomains')
    return response


@app.route('/')
def index():
    """Public landing page."""
    return render_template('landing.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Authenticate the dashboard administrator."""
    if app.config['TESTING'] is False and not (
        app.config.get('ADMIN_USERNAME') and app.config.get('ADMIN_PASSWORD')
    ):
        abort(503)

    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        valid_username = hmac.compare_digest(
            username.encode('utf-8'), app.config['ADMIN_USERNAME'].encode('utf-8')
        )
        valid_password = hmac.compare_digest(
            password.encode('utf-8'), app.config['ADMIN_PASSWORD'].encode('utf-8')
        )
        if valid_username and valid_password:
            session.clear()
            session['authenticated'] = True
            session.permanent = True
            _csrf_token()
            next_url = request.form.get('next', '')
            parsed_next = urlsplit(next_url)
            if (
                not parsed_next.scheme
                and not parsed_next.netloc
                and parsed_next.path.startswith('/')
                and not parsed_next.path.startswith('//')
                and '\\' not in parsed_next.path
            ):
                return redirect(next_url)
            return redirect(url_for('dashboard'))
        flash('Invalid username or password.', 'danger')

    return render_template('login.html', next=request.args.get('next', ''))


@app.route('/logout', methods=['POST'])
@login_required
def logout():
    """End the current administrator session."""
    session.clear()
    return redirect(url_for('index'))


@app.route('/dashboard')
@login_required
def dashboard():
    """Private dashboard page."""
    return render_template('index.html')


@app.route('/calls')
@login_required
def calls():
    """Private call logs page."""
    return render_template('calls.html')


@app.route('/settings')
@login_required
def settings():
    """Private settings page."""
    return render_template('settings.html')


# API Endpoints
@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'message': 'Voice Bot is running'
    }), 200


@app.route('/api/calls', methods=['GET'])
@login_required
def get_calls():
    """Get all calls"""
    from database.models import Call
    try:
        calls = Call.query.all()
        return jsonify({
            'status': 'success',
            'calls': [call.to_dict() for call in calls]
        }), 200
    except Exception as e:
        logger.error(f"Error fetching calls: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/api/calls/<int:call_id>', methods=['GET'])
@login_required
def get_call(call_id):
    """Get specific call details"""
    from database.models import Call
    try:
        call = Call.query.get(call_id)
        if not call:
            return jsonify({
                'status': 'error',
                'message': 'Call not found'
            }), 404
        return jsonify({
            'status': 'success',
            'call': call.to_dict()
        }), 200
    except Exception as e:
        logger.error(f"Error fetching call: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.route('/webhook/call', methods=['POST'])
def incoming_call():
    """Webhook for incoming calls from Asterisk"""
    webhook_token = app.config.get('ASTERISK_WEBHOOK_TOKEN')
    if not webhook_token:
        return jsonify({'status': 'error', 'message': 'Webhook is not configured'}), 503
    supplied_token = request.headers.get('Authorization', '')
    expected_token = f'Bearer {webhook_token}'
    if not hmac.compare_digest(supplied_token.encode('utf-8'), expected_token.encode('utf-8')):
        return jsonify({'status': 'error', 'message': 'Unauthorized'}), 401

    try:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({'status': 'error', 'message': 'A JSON object is required'}), 400
        logger.info("Incoming call webhook received")
        
        from call_handler.call_manager import CallManager
        call_manager = CallManager()
        result = call_manager.handle_incoming_call(data)
        
        return jsonify({
            'status': 'success',
            'message': 'Call received and processing',
            'result': result
        }), 200
    except Exception:
        logger.exception("Error handling incoming call")
        return jsonify({
            'status': 'error',
            'message': 'Unable to process incoming call'
        }), 500


@app.route('/api/process_speech', methods=['POST'])
@login_required
def process_speech():
    """Process speech input"""
    try:
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify({'status': 'error', 'message': 'A JSON object is required'}), 400
        user_input = data.get('text')
        call_id = data.get('call_id')
        
        if not isinstance(user_input, str) or not user_input.strip():
            return jsonify({
                'status': 'error',
                'message': 'Non-empty text is required'
            }), 400
        if len(user_input) > 4000:
            return jsonify({'status': 'error', 'message': 'Text must be 4000 characters or fewer'}), 413
        
        from ai_engine.openai_client import OpenAIClient
        ai_client = OpenAIClient()
        response = ai_client.get_response(user_input)
        
        return jsonify({
            'status': 'success',
            'response': response,
            'call_id': call_id
        }), 200
    except Exception:
        logger.exception("Error processing speech")
        return jsonify({
            'status': 'error',
            'message': 'Unable to process speech'
        }), 502


@app.route('/api/stats', methods=['GET'])
@login_required
def get_stats():
    """Get call statistics"""
    from database.models import Call
    try:
        total_calls = Call.query.count()
        answered_calls = Call.query.filter_by(status='answered').count()
        missed_calls = Call.query.filter_by(status='missed').count()
        
        return jsonify({
            'status': 'success',
            'stats': {
                'total_calls': total_calls,
                'answered_calls': answered_calls,
                'missed_calls': missed_calls
            }
        }), 200
    except Exception as e:
        logger.error(f"Error fetching stats: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500


@app.errorhandler(404)
def not_found(error):
    """404 error handler"""
    return jsonify({
        'status': 'error',
        'message': 'Resource not found'
    }), 404


@app.errorhandler(500)
def internal_error(error):
    """500 error handler"""
    logger.error(f"Internal error: {str(error)}")
    return jsonify({
        'status': 'error',
        'message': 'Internal server error'
    }), 500


if __name__ == '__main__':
    app.run(
        host=app.config['SERVER_HOST'],
        port=app.config['SERVER_PORT'],
        debug=app.config['DEBUG']
    )
