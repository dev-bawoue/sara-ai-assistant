"""
Configuration et variables d'environnement pour Sara AI Assistant
Version 5.5 - Configuration centralisée
"""

import os
from typing import List

# Configuration de l'environnement
PROJECT_ID = "precise-equator-274319"
DATAPLEX_LOCATION = "us-central1"
ENVIRONMENT = "production"
GOOGLE_API_KEY = "AIzaSyDXO_dwAeQ0RfpX6FgrZjyCz_8q7UHPmqA"

# Configuration CORS
CORS_ORIGINS: List[str] = [
    "http://localhost:3000",
    "http://localhost:8000",
    "https://sara-frontend-1024279616298.us-east1.run.app",
    "https://sara-api-update-1024279616298.us-east1.run.app",
]

# Configuration de l'application
APP_CONFIG = {
    "title": "Sara AI Assistant",
    "version": "5.5.0",
    "description": "Assistant IA avec accès au catalogue universel BigQuery et Dataplex"
}

# Limites de requête
QUERY_TIMEOUT_MINUTES = 30
DEFAULT_LIMIT = 1000
MAX_HISTORY_LIMIT = 100