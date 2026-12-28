import os
import re

original_flask_env = os.environ.get('FLASK_ENV')
os.environ['FLASK_ENV'] = 'testing'

from app import app, db
from database.models import Call

if original_flask_env is None:
    os.environ.pop('FLASK_ENV', None)
else:
    os.environ['FLASK_ENV'] = original_flask_env


def _csrf_token(response):
    match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
    assert match
    return match.group(1).decode()


def setup_function():
    with app.app_context():
        db.drop_all()
        db.create_all()


def test_public_landing_and_health():
    client = app.test_client()
    assert client.get('/').status_code == 200
    response = client.get('/api/health')
    assert response.status_code == 200
    assert response.json['status'] == 'healthy'


def test_private_pages_and_apis_require_login():
    client = app.test_client()
    assert client.get('/dashboard').status_code == 302
    assert client.get('/calls').status_code == 302
    assert client.get('/settings').status_code == 302
    assert client.get('/api/calls').status_code == 401
    assert client.get('/api/stats').status_code == 401
    assert client.post('/api/process_speech', json={'text': 'hello'}).status_code == 401


def test_login_requires_csrf_and_grants_private_access():
    client = app.test_client()
    page = client.get('/login')
    csrf_token = _csrf_token(page)
    assert client.post('/login', data={
        'username': app.config['ADMIN_USERNAME'],
        'password': app.config['ADMIN_PASSWORD'],
    }).status_code == 400
    assert client.post('/login', data={
        'csrf_token': 'недопустимый-token',
        'username': app.config['ADMIN_USERNAME'],
        'password': app.config['ADMIN_PASSWORD'],
    }).status_code == 400

    response = client.post('/login', data={
        'csrf_token': csrf_token,
        'username': app.config['ADMIN_USERNAME'],
        'password': app.config['ADMIN_PASSWORD'],
    })
    assert response.status_code == 302
    assert client.get('/dashboard').status_code == 200
    assert client.get('/api/calls').json['status'] == 'success'


def test_login_rejects_invalid_credentials():
    client = app.test_client()
    page = client.get('/login')
    response = client.post('/login', data={
        'csrf_token': _csrf_token(page),
        'username': 'wrong-user',
        'password': 'wrong-password',
    })
    assert response.status_code == 200
    assert b'Invalid username or password' in response.data


def test_authenticated_dashboard_reads_call_data():
    with app.app_context():
        db.session.add(Call(caller_number='+15551234567', status='answered'))
        db.session.commit()

    client = app.test_client()
    page = client.get('/login')
    client.post('/login', data={
        'csrf_token': _csrf_token(page),
        'username': app.config['ADMIN_USERNAME'],
        'password': app.config['ADMIN_PASSWORD'],
    })

    calls = client.get('/api/calls')
    stats = client.get('/api/stats')
    assert calls.status_code == 200
    assert calls.json['calls'][0]['caller_number'] == '+15551234567'
    assert stats.json['stats']['total_calls'] == 1
    assert stats.json['stats']['answered_calls'] == 1


def test_webhook_requires_configured_bearer_token(monkeypatch):
    client = app.test_client()
    monkeypatch.setitem(app.config, 'ASTERISK_WEBHOOK_TOKEN', None)
    assert client.post('/webhook/call', json={'from': '+1000'}).status_code == 503

    monkeypatch.setitem(app.config, 'ASTERISK_WEBHOOK_TOKEN', 'a-long-test-token')
    response = client.post('/webhook/call', json={'from': '+1000'})
    assert response.status_code == 401
    assert response.json['message'] == 'Unauthorized'
