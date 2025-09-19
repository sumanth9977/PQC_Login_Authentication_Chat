#!/usr/bin/env python3
"""
Unified Configuration for ML-KEM Multi-Service Architecture

Services:
- Port 5000: 3x3 KEM Demo (three_by_three_kem.py)
- Port 5001: Authentication Server (ml-kem-signin.py)  
- Port 5002: Secure Chat Server (chat.py)

Environment Variables:
- FLASK_ENV: development/production/testing
- JWT_SECRET_KEY: Shared secret for JWT signing (production)
- DATABASE_URL: Database connection string (future)
- REDIS_URL: Redis connection for session storage (future)
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class BaseConfig:
    """Base configuration with common settings"""
    
    # Flask Core Settings
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'ml-kem-dev-secret-key-change-in-production'
    DEBUG = False
    TESTING = False
    
    # Server Configuration
    HOST = os.environ.get('HOST', '0.0.0.0')
    
    # CORS Configuration
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', '*')
    
    # JWT Configuration (Shared across signin and chat services)
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'ml-kem-jwt-secret-change-in-production')
    JWT_ALGORITHM = 'HS256'
    JWT_EXPIRY_HOURS = int(os.environ.get('JWT_EXPIRY_HOURS', 24))
    JWT_CUSTOM_ALG_NAME = 'mlds65'  # Post-quantum algorithm identifier
    
    # ML-KEM Configuration
    ML_KEM_ALGORITHM = os.environ.get('ML_KEM_ALGORITHM', 'ML-KEM-768')
    DEFAULT_MODULUS = int(os.environ.get('DEFAULT_MODULUS', 17))  # For 3x3 demo
    
    # Database Configuration (Future use)
    DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///ml_kem.db')
    
    # Redis Configuration (Future use for chat sessions)
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
    
    # Logging Configuration
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Rate Limiting (Future use)
    RATE_LIMIT_ENABLED = os.environ.get('RATE_LIMIT_ENABLED', 'True').lower() == 'true'
    RATE_LIMIT_DEFAULT = os.environ.get('RATE_LIMIT_DEFAULT', '100/hour')
    
    # Security Headers
    SECURITY_HEADERS = {
        'Content-Security-Policy': "default-src 'self'",
        'X-Content-Type-Options': 'nosniff',
        'X-Frame-Options': 'DENY',
        'X-XSS-Protection': '1; mode=block'
    }

class ServiceConfig:
    """Service-specific port and feature configurations"""
    
    # Service Definitions
    SERVICES = {
        'kem_demo': {
            'name': '3x3 KEM Demo',
            'port': int(os.environ.get('KEM_DEMO_PORT', 5000)),
            'module': 'three_by_three_kem',
            'description': 'Educational 3x3 Matrix ML-KEM Implementation',
            'features': ['matrix_operations', 'step_by_step_demo', 'educational']
        },
        'signin': {
            'name': 'ML-KEM Authentication',
            'port': int(os.environ.get('SIGNIN_PORT', 5001)),
            'module': 'ml-kem-signin',
            'description': 'Post-Quantum Authentication Server',
            'features': ['ml_kem_768', 'jwt_auth', 'postman_testing']
        },
        'chat': {
            'name': 'Secure Chat',
            'port': int(os.environ.get('CHAT_PORT', 5002)),
            'module': 'chat',
            'description': 'End-to-End Encrypted Messaging',
            'features': ['e2e_encryption', 'ml_kem_exchange', 'real_time_chat']
        }
    }
    
    # Service URLs (for cross-service communication)
    @classmethod
    def get_service_url(cls, service_name: str, host: str = None) -> str:
        """Get full URL for a service"""
        if service_name not in cls.SERVICES:
            raise ValueError(f"Unknown service: {service_name}")
        
        if host is None:
            host = os.environ.get('PUBLIC_HOST', '0.0.0.0')
        
        port = cls.SERVICES[service_name]['port']
        return f"http://{host}:{port}"
    
    # EC2 Configuration
    EC2_PUBLIC_IP = os.environ.get('EC2_PUBLIC_IP', '3.233.82.183')
    
    @classmethod
    def get_production_urls(cls) -> dict:
        """Get production URLs for all services"""
        return {
            service: cls.get_service_url(service, cls.EC2_PUBLIC_IP)
            for service in cls.SERVICES.keys()
        }

class DevelopmentConfig(BaseConfig):
    """Development environment configuration"""
    DEBUG = True
    
    # Development-specific settings
    FLASK_ENV = 'development'
    
    # Relaxed CORS for development
    CORS_ORIGINS = ['http://localhost:3000', 'http://localhost:3001', 'http://127.0.0.1:3000']
    
    # Development database
    DATABASE_URL = 'sqlite:///ml_kem_dev.db'
    
    # Verbose logging
    LOG_LEVEL = 'DEBUG'

class ProductionConfig(BaseConfig):
    """Production environment configuration"""
    DEBUG = False
    
    # Production-specific settings
    FLASK_ENV = 'production'
    
    # Strict CORS for production
    CORS_ORIGINS = [
        f'http://{ServiceConfig.EC2_PUBLIC_IP}:3000',  # React app
        f'https://{ServiceConfig.EC2_PUBLIC_IP}:3000',  # HTTPS React app
    ]
    
    # Production database (PostgreSQL recommended)
    DATABASE_URL = os.environ.get('DATABASE_URL', 'postgresql://user:pass@localhost/ml_kem_prod')
    
    # Production Redis
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
    
    # Production logging
    LOG_LEVEL = 'INFO'
    
    # Enable security features
    RATE_LIMIT_ENABLED = True
    
    # Production JWT settings
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or BaseConfig.JWT_SECRET_KEY
    if JWT_SECRET_KEY == BaseConfig.JWT_SECRET_KEY:
        import warnings
        warnings.warn("Using default JWT secret in production! Set JWT_SECRET_KEY environment variable.")

class TestingConfig(BaseConfig):
    """Testing environment configuration"""
    TESTING = True
    DEBUG = True
    
    # Test-specific settings
    FLASK_ENV = 'testing'
    
    # In-memory database for tests
    DATABASE_URL = 'sqlite:///:memory:'
    
    # Test-specific JWT (shorter expiry)
    JWT_EXPIRY_HOURS = 1
    
    # Disable rate limiting for tests
    RATE_LIMIT_ENABLED = False
    
    # Test logging
    LOG_LEVEL = 'ERROR'  # Reduce noise in tests

class DockerConfig(BaseConfig):
    """Docker container configuration"""
    DEBUG = False
    
    # Docker-specific settings
    HOST = '0.0.0.0'
    
    # Docker service URLs (internal networking)
    DOCKER_INTERNAL_URLS = {
        'kem_demo': 'http://kem-demo:5000',
        'signin': 'http://signin:5001', 
        'chat': 'http://chat:5002'
    }
    
    # Use environment variables for Docker secrets
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY')
    DATABASE_URL = os.environ.get('DATABASE_URL')
    REDIS_URL = os.environ.get('REDIS_URL')

# Configuration mapping
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'docker': DockerConfig,
    'default': DevelopmentConfig
}

def get_config(config_name: str = None):
    """Get configuration class based on environment"""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development').lower()
    
    return config.get(config_name, config['default'])

def get_service_config(service_name: str):
    """Get configuration for specific service"""
    if service_name not in ServiceConfig.SERVICES:
        raise ValueError(f"Unknown service: {service_name}")
    
    return ServiceConfig.SERVICES[service_name]

# Demo Users (for development/testing)
DEMO_USERS = {
    'alice': 'wonderland',
    'bob': 'builder123',
    'charlie': 'chocolate456',
    'demo': 'demo123'
}

# Feature Flags
FEATURES = {
    'ENABLE_REGISTRATION': os.environ.get('ENABLE_REGISTRATION', 'True').lower() == 'true',
    'ENABLE_CHAT': os.environ.get('ENABLE_CHAT', 'True').lower() == 'true',
    'ENABLE_FILE_UPLOAD': os.environ.get('ENABLE_FILE_UPLOAD', 'False').lower() == 'true',
    'ENABLE_WEBSOCKETS': os.environ.get('ENABLE_WEBSOCKETS', 'False').lower() == 'true',
    'ENABLE_METRICS': os.environ.get('ENABLE_METRICS', 'True').lower() == 'true'
}

Config = DevelopmentConfig

# Export commonly used configurations
__all__ = [
    'config',
    'get_config', 
    'get_service_config',
    'ServiceConfig',
    'BaseConfig',
    'DevelopmentConfig',
    'ProductionConfig',
    'TestingConfig',
    'DockerConfig',
    'Config',  # Add Config to exports
    'DEMO_USERS',
    'FEATURES'
]