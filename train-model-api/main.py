"""
Application principale Sara AI Assistant - Version Modulaire 
Version 5.5 - Application FastAPI avec architecture propre et modulaire
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from datetime import datetime
import logging
import sys
import uvicorn

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Imports de configuration
from config import APP_CONFIG, CORS_ORIGINS, ENVIRONMENT, PROJECT_ID, DATAPLEX_LOCATION

# Imports des services principaux
from services.managers_service import ManagersService
from services.ai_service import AIService
from services.query_service import QueryService

# Imports des routes
from routes.routes_basic import BasicRoutes
from routes.routes_query import QueryRoutes
from routes.routes_data import DataRoutes

class SaraAIApplication:
    """Classe principale pour l'application Sara AI Assistant"""
    
    def __init__(self):
        self.app = None
        self.managers_service = None
        self.ai_service = None
        self.query_service = None
        self._initialize_application()
    
    def _initialize_application(self):
        """Initialiser l'application FastAPI et tous les services"""
        logger.info("🚀 Initialisation de l'application Sara AI Assistant v5.5")
        
        # Créer l'application FastAPI
        self.app = FastAPI(
            title=APP_CONFIG["title"],
            version=APP_CONFIG["version"],
            description=APP_CONFIG["description"]
        )
        
        # Configurer CORS
        self._setup_cors()
        
        # Initialiser les services
        self._initialize_services()
        
        # Configurer les routes
        self._setup_routes()
        
        # Configurer les gestionnaires d'exceptions
        self._setup_exception_handlers()
        
        logger.info("✅ Application Sara AI Assistant v5.5 initialisée avec succès")
    
    def _setup_cors(self):
        """Configurer le middleware CORS"""
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=CORS_ORIGINS,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            allow_headers=["*"],
        )
        logger.info("✅ Middleware CORS configuré")
    
    def _initialize_services(self):
        """Initialiser tous les services nécessaires"""
        logger.info("🔧 Initialisation des services...")
        
        # Initialiser les gestionnaires de données
        try:
            self.managers_service = ManagersService()
            logger.info("✅ Service des gestionnaires initialisé")
        except Exception as e:
            logger.error(f"❌ Erreur lors de l'initialisation du service des gestionnaires: {e}")
            self.managers_service = None
        
        # Initialiser le service IA
        try:
            self.ai_service = AIService()
            logger.info("✅ Service IA initialisé")
        except Exception as e:
            logger.error(f"❌ Erreur lors de l'initialisation du service IA: {e}")
            self.ai_service = None
        
        # Initialiser le service de requêtes
        try:
            self.query_service = QueryService()
            logger.info("✅ Service de requêtes initialisé")
        except Exception as e:
            logger.error(f"❌ Erreur lors de l'initialisation du service de requêtes: {e}")
            self.query_service = None
        
        logger.info("🎯 Tous les services ont été initialisés")
    
    def _setup_routes(self):
        """Configurer toutes les routes de l'application"""
        logger.info("🛣️ Configuration des routes...")
        
        # Vérifier que les services principaux sont disponibles
        if self.managers_service and self.ai_service and self.query_service:
            # Routes de base (statut, santé, aide)
            basic_routes = BasicRoutes(
                self.managers_service,
                self.ai_service,
                self.query_service
            )
            self.app.include_router(basic_routes.router, tags=["Basic"])
            logger.info("✅ Routes de base configurées")
            
            # Routes de requêtes (chat, exécution, découverte)
            query_routes = QueryRoutes(
                self.managers_service,
                self.ai_service,
                self.query_service
            )
            self.app.include_router(query_routes.router, tags=["Queries"])
            logger.info("✅ Routes de requêtes configurées")
            
            # Routes de données (endpoints spécifiques)
            data_routes = DataRoutes(
                self.managers_service,
                self.ai_service,
                self.query_service
            )
            self.app.include_router(data_routes.router, tags=["Data"])
            logger.info(" Routes de données configurées")
            
        else:
            logger.warning(" Certains services non disponibles - routes limitées")
            # Créer au moins une route de base même en cas de problème
            self._create_fallback_routes()
    
    def _create_fallback_routes(self):
        """Créer des routes de secours si les services ne sont pas disponibles"""
        @self.app.get("/")
        async def fallback_root():
            return {
                "message": "Sara AI Assistant v5.5 - Mode de secours",
                "version": "5.5.0",
                "status": "services_limited",
                "error": "Certains services ne sont pas disponibles",
                "available_endpoints": ["/health", "/"]
            }
        
        @self.app.get("/health")
        async def fallback_health():
            return {
                "status": "partial",
                "version": "5.5.0",
                "timestamp": datetime.utcnow().isoformat(),
                "services": {
                    "managers_service": self.managers_service is not None,
                    "ai_service": self.ai_service is not None,
                    "query_service": self.query_service is not None
                },
                "mode": "fallback"
            }
        
        logger.info("⚠️ Routes de secours créées")
    
    def _setup_exception_handlers(self):
        """Configurer les gestionnaires d'exceptions globaux"""
        
        @self.app.exception_handler(HTTPException)
        async def http_exception_handler(request, exc):
            return JSONResponse(
                status_code=exc.status_code,
                content={
                    "success": False,
                    "error": exc.detail,
                    "version": "5.5.0",
                    "timestamp": datetime.utcnow().isoformat(),
                    "request_path": str(request.url.path) if request else "unknown"
                }
            )
        
        @self.app.exception_handler(Exception)
        async def global_exception_handler(request, exc):
            logger.error(f"❌ Erreur non gérée: {exc}")
            return JSONResponse(
                status_code=500,
                content={
                    "success": False,
                    "error": "Erreur interne du serveur",
                    "version": "5.5.0",
                    "timestamp": datetime.utcnow().isoformat(),
                    "request_path": str(request.url.path) if request else "unknown"
                }
            )
        
        logger.info("✅ Gestionnaires d'exceptions configurés")
    
    def get_app(self):
        """Obtenir l'instance FastAPI"""
        return self.app
    
    def start_server(self, host="0.0.0.0", port=8000, reload=None):
        """Démarrer le serveur avec configuration appropriée"""
        # Déterminer si le rechargement automatique doit être activé
        if reload is None:
            reload = (ENVIRONMENT == "development")
        
        # Afficher le statut final des services
        self._display_services_status()
        
        # Démarrer le serveur
        logger.info(f"🚀 Démarrage du serveur sur {host}:{port}")
        logger.info(f"🌍 Environnement: {ENVIRONMENT}")
        logger.info(f"🔄 Rechargement automatique: {reload}")
        
        try:
            uvicorn.run(self.app, host=host, port=port, reload=reload)
        except Exception as e:
            logger.error(f"❌ Erreur lors du démarrage du serveur: {e}")
            sys.exit(1)
    
    def _display_services_status(self):
        """Afficher le statut de tous les services"""
        logger.info("=" * 60)
        logger.info("🚀 DÉMARRAGE DE SARA AI ASSISTANT v5.5 avec SQL CORRIGÉ")
        logger.info("=" * 60)
        
        # Statut des services principaux
        services_status = {
            "managers_service": "✅ Initialisé" if self.managers_service else "❌ Non disponible",
            "ai_service": "✅ Initialisé" if self.ai_service else "❌ Non disponible",
            "query_service": "✅ Initialisé" if self.query_service else "❌ Non disponible"
        }
        
        logger.info("📊 STATUT DES SERVICES PRINCIPAUX:")
        for service, status in services_status.items():
            logger.info(f"   {service}: {status}")
        
        # Statut des connexions externes
        if self.managers_service:
            dataplex_connected = self.managers_service.is_dataplex_connected()
            bq_connected = self.managers_service.is_bigquery_connected()
            
            logger.info("🔗 STATUT DES CONNEXIONS EXTERNES:")
            logger.info(f"   Dataplex: {'✅ Connecté' if dataplex_connected else '❌ Non connecté'}")
            logger.info(f"   BigQuery Enhanced: {'✅ Connecté' if bq_connected else '❌ Non connecté'}")
        
        if self.ai_service:
            gemini_connected = self.ai_service.is_connected()
            logger.info(f"   Gemini AI: {'✅ Connecté' if gemini_connected else '❌ Non connecté'}")
        
        # Configuration
        logger.info("⚙️ CONFIGURATION:")
        logger.info(f"   Environnement: {ENVIRONMENT}")
        logger.info(f"   ID Projet: {PROJECT_ID}")
        logger.info(f"   Location Dataplex: {DATAPLEX_LOCATION}")
        
        # Fonctionnalités disponibles
        logger.info("🎯 FONCTIONNALITÉS:")
        logger.info("   ✅ Formatage SQL: CORRIGÉ")
        logger.info("   ✅ Endpoints données client: AJOUTÉS")
        logger.info("   ✅ Validation sécurité: AMÉLIORÉE")
        logger.info("   ✅ Architecture modulaire: IMPLÉMENTÉE")
        
        logger.info("=" * 60)
    
    def get_services_info(self):
        """Obtenir des informations détaillées sur tous les services"""
        info = {
            "version": "5.5.0",
            "timestamp": datetime.utcnow().isoformat(),
            "services": {}
        }
        
        # Informations sur le service des gestionnaires
        if self.managers_service:
            info["services"]["managers"] = {
                "available": True,
                "dataplex_connected": self.managers_service.is_dataplex_connected(),
                "bigquery_connected": self.managers_service.is_bigquery_connected()
            }
        else:
            info["services"]["managers"] = {"available": False}
        
        # Informations sur le service IA
        if self.ai_service:
            info["services"]["ai"] = {
                "available": True,
                "gemini_connected": self.ai_service.is_connected()
            }
        else:
            info["services"]["ai"] = {"available": False}
        
        # Informations sur le service de requêtes
        if self.query_service:
            info["services"]["queries"] = {
                "available": True,
                "pending_count": self.query_service.get_pending_count()
            }
        else:
            info["services"]["queries"] = {"available": False}
        
        return info


# Créer l'instance globale de l'application
sara_app = SaraAIApplication()
app = sara_app.get_app()

# Point d'entrée principal
def main():
    """Point d'entrée principal du script"""
    try:
        logger.info("🎬 Lancement de Sara AI Assistant v5.5")
        sara_app.start_server()
    except KeyboardInterrupt:
        logger.info("⏹️ Arrêt demandé par l'utilisateur")
    except Exception as e:
        logger.error(f"❌ Erreur fatale: {e}")
        sys.exit(1)

# Fonction pour démarrage en développement
def dev():
    """Point d'entrée pour le développement avec rechargement automatique"""
    logger.info("🔧 Mode développement activé")
    sara_app.start_server(reload=True)

# Fonction pour démarrage en production
def prod():
    """Point d'entrée pour la production"""
    logger.info("🏭 Mode production activé")
    sara_app.start_server(reload=False)

if __name__ == "__main__":
    main()