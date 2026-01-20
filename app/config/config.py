# app/config.py
"""
Configuration principale de l'application
"""

# Import des settings depuis le dossier config
try:
    from app.config.settings import (
        USERS,
        DATA_PATH,
        COLUMNS,
        EVALUATION_CRITERIA,
        CHART_COLORS
    )
except ImportError:
    # Fallback si le module n'existe pas
    USERS = {}
    DATA_PATH = "data/evaluation_formation_francais.csv"
    COLUMNS = {}
    EVALUATION_CRITERIA = []
    CHART_COLORS = {}

# Configuration de l'API
API_PORT = 8000
API_HOST = "0.0.0.0"
DEBUG = True
RELOAD = True

# Configuration de la base de données
DATABASE_CONFIG = {
    'driver': 'sqlite',
    'database': 'evaluations.db',
    'echo': False
}

# Configuration des chemins
BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR.parent / "static"
TEMPLATES_DIR = BASE_DIR.parent / "templates"

# Configuration du logging
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'standard',
            'level': 'INFO'
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': 'app.log',
            'formatter': 'standard',
            'level': 'DEBUG'
        }
    },
    'loggers': {
        'app': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': True
        }
    }
}

# Exporter les settings comme un objet unique
class Settings:
    def __init__(self):
        self.USERS = USERS
        self.DATA_PATH = DATA_PATH
        self.COLUMNS = COLUMNS
        self.EVALUATION_CRITERIA = EVALUATION_CRITERIA
        self.CHART_COLORS = CHART_COLORS
        self.API_PORT = API_PORT
        self.API_HOST = API_HOST
        self.DEBUG = DEBUG
        self.RELOAD = RELOAD
        self.DATABASE_CONFIG = DATABASE_CONFIG
        self.BASE_DIR = BASE_DIR
        self.STATIC_DIR = STATIC_DIR
        self.TEMPLATES_DIR = TEMPLATES_DIR
        self.LOGGING_CONFIG = LOGGING_CONFIG

# Instance unique de settings
settings = Settings()