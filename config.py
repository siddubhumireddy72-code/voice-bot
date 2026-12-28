"""
Configuration Management for Voice Bot
"""
import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


def _as_bool(value, default=False):
    """Parse common environment-variable boolean values."""
    if value is None:
        return default
    return value.strip().lower() in {'1', 'true', 'yes', 'on'}


class Config:
    """Base configuration"""
    
    # Flask
    FLASK_ENV = os.getenv('FLASK_ENV', 'development')
    DEBUG = _as_bool(os.getenv('DEBUG'), default=FLASK_ENV != 'production')
    SECRET_KEY = os.getenv('FLASK_SECRET_KEY')
    ADMIN_USERNAME = os.getenv('ADMIN_USERNAME')
    ADMIN_PASSWORD = os.getenv('ADMIN_PASSWORD')
    ASTERISK_WEBHOOK_TOKEN = os.getenv('ASTERISK_WEBHOOK_TOKEN')
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = FLASK_ENV == 'production'
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    MAX_CONTENT_LENGTH = 64 * 1024
    
    # Server
    SERVER_HOST = os.getenv('SERVER_HOST', '0.0.0.0')
    SERVER_PORT = int(os.getenv('PORT', os.getenv('SERVER_PORT', 5000)))
    
    # Database
    SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', 'sqlite:///voice_bot.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {'pool_pre_ping': True}
    
    # OpenAI
    OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
    OPENAI_MODEL = os.getenv('OPENAI_MODEL', 'gpt-3.5-turbo')
    
    # Asterisk
    ASTERISK_HOST = os.getenv('ASTERISK_HOST', 'localhost')
    ASTERISK_PORT = int(os.getenv('ASTERISK_PORT', 5060))
    ASTERISK_USER = os.getenv('ASTERISK_USER', '')
    ASTERISK_PASSWORD = os.getenv('ASTERISK_PASSWORD', '')
    ASTERISK_CONTEXT = os.getenv('ASTERISK_CONTEXT', 'from-internal')
    
    # Speech
    SPEECH_LANGUAGE = os.getenv('SPEECH_LANGUAGE', 'en-US')
    SPEECH_RATE = float(os.getenv('SPEECH_RATE', 1.0))
    SPEECH_VOLUME = float(os.getenv('SPEECH_VOLUME', 1.0))
    
    # Call Settings
    DEFAULT_GREETING = os.getenv('DEFAULT_GREETING', 'Hello! You have reached the voice bot.')
    DEFAULT_MAX_CALL_DURATION = int(os.getenv('DEFAULT_MAX_CALL_DURATION', 300))
    DEFAULT_SILENCE_TIMEOUT = int(os.getenv('DEFAULT_SILENCE_TIMEOUT', 10))


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = Config.DEBUG
    TESTING = False


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False


class TestingConfig(Config):
    """Testing configuration"""
    DEBUG = True
    TESTING = True
    SECRET_KEY = 'test-session-secret-key'
    ADMIN_USERNAME = 'test-admin'
    ADMIN_PASSWORD = 'test-password'
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}
