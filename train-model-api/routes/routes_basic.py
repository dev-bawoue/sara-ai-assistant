"""
Routes de base pour Sara AI Assistant
Version 5.5 - Routes de statut, santé et documentation
"""

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from datetime import datetime
from typing import Dict, Any
from config import PROJECT_ID, DATAPLEX_LOCATION, ENVIRONMENT

class BasicRoutes:
    """Classe pour gérer les routes de base"""
    
    def __init__(self, managers_service, ai_service, query_service):
        self.router = APIRouter()
        self.managers_service = managers_service
        self.ai_service = ai_service
        self.query_service = query_service
        self._setup_routes()
    
    def _setup_routes(self):
        """Configurer toutes les routes de base"""
        self.router.get("/")(self.root)
        self.router.get("/health")(self.health)
        self.router.get("/dataplex-status")(self.dataplex_status)
        self.router.get("/bigquery-status")(self.bigquery_status)
        self.router.get("/stats")(self.get_system_stats)
        self.router.get("/help")(self.get_help)
        self.router.get("/pending")(self.get_pending_queries)
    
    async def root(self):
        """Route racine - Informations de statut du service v5.5"""
        dataplex_connected = self.managers_service.is_dataplex_connected()
        bq_connected = self.managers_service.is_bigquery_connected()
        
        return {
            "message": "Sara AI Assistant v5.5 avec gestion SQL corrigée fonctionne!",
            "version": "5.5.0",
            "environment": ENVIRONMENT,
            "project_id": PROJECT_ID,
            "dataplex_location": DATAPLEX_LOCATION,
            "features": {
                "dataplex_universal_catalog": self.managers_service.dataplex_manager is not None,
                "enhanced_bigquery_integration": self.managers_service.enhanced_bq_manager is not None,
                "ai_assistant": self.ai_service.is_connected(),
                "fixed_sql_formatting": True,
                "customer_data_endpoints": True,
                "query_execution": True,
                "metadata_discovery": True,
                "table_schema_inspection": True
            },
            "endpoints": {
                "ask": "POST /ask - Poser une question à Sara avec contexte Dataplex",
                "execute": "POST /execute - Exécuter une requête SQL en attente",
                "get-customer-data": "GET /get-customer-data - Obtenir les données client",
                "get-mixedtypes": "GET /get-mixedtypes - Obtenir les données mixedtypesupdate",
                "execute-direct": "POST /execute-direct - Exécuter SQL directement (développement)",
                "discover": "POST /discover - Découvrir les données disponibles",
                "tables": "GET /tables - Lister toutes les tables accessibles",
                "schema": "GET /schema/{dataset}/{table} - Obtenir le schéma de table",
                "health": "GET /health - Vérifier la santé du service"
            },
            "status": {
                "gemini_connected": self.ai_service.is_connected(),
                "dataplex_connected": dataplex_connected,
                "bigquery_connected": bq_connected,
                "enhanced_features_available": dataplex_connected and bq_connected,
                "sql_formatting_fixed": True
            }
        }
    
    async def health(self):
        """Point de contrôle de santé v5.5"""
        dataplex_connected = self.managers_service.is_dataplex_connected()
        bq_connected = self.managers_service.is_bigquery_connected()
        
        health_status = {
            "status": "healthy",
            "version": "5.5.0",
            "timestamp": datetime.utcnow().isoformat(),
            "services": {
                "gemini_connected": self.ai_service.is_connected(),
                "dataplex_connected": dataplex_connected,
                "bigquery_connected": bq_connected,
                "enhanced_integration": dataplex_connected and bq_connected
            },
            "pending_queries": self.query_service.get_pending_count(),
            "environment": ENVIRONMENT,
            "capabilities": {
                "metadata_discovery": dataplex_connected,
                "query_execution": bq_connected,
                "schema_inspection": bq_connected,
                "ai_assistance": self.ai_service.is_connected(),
                "fixed_sql_handling": True
            }
        }
        
        return health_status
    
    async def dataplex_status(self):
        """Obtenir le statut de connexion Dataplex détaillé v5.5"""
        dataplex_manager = self.managers_service.get_dataplex_manager()
        
        if not dataplex_manager:
            return {
                "connected": False,
                "error": "Manager Dataplex non initialisé",
                "project_id": PROJECT_ID,
                "location": DATAPLEX_LOCATION,
                "help": "Vérifier que dataplex_manager.py est dans le même répertoire"
            }
        
        status = dataplex_manager.get_connection_status()
        status.update({
            "version": "5.5.0",
            "project_id": PROJECT_ID,
            "location": DATAPLEX_LOCATION,
            "environment": ENVIRONMENT
        })
        return status
    
    async def bigquery_status(self):
        """Obtenir le statut de connexion BigQuery Enhanced détaillé v5.5"""
        bq_manager = self.managers_service.get_bigquery_manager()
        
        if not bq_manager:
            return {
                "connected": False,
                "error": "Manager BigQuery Enhanced non initialisé",
                "project_id": PROJECT_ID,
                "help": "Vérifier que enhanced_bigquery_manager.py est dans le même répertoire"
            }
        
        status = bq_manager.get_connection_status()
        status.update({
            "version": "5.5.0",
            "project_id": PROJECT_ID,
            "environment": ENVIRONMENT,
            "sql_formatting_fixed": True
        })
        return status
    
    async def get_system_stats(self):
        """Obtenir les statistiques système v5.5"""
        dataplex_manager = self.managers_service.get_dataplex_manager()
        bq_manager = self.managers_service.get_bigquery_manager()
        
        stats = {
            "version": "5.5.0",
            "timestamp": datetime.utcnow().isoformat(),
            "pending_queries": self.query_service.get_pending_count(),
            "services": {
                "gemini_connected": self.ai_service.is_connected(),
                "dataplex_connected": self.managers_service.is_dataplex_connected(),
                "bigquery_connected": self.managers_service.is_bigquery_connected()
            },
            "environment": ENVIRONMENT,
            "project_id": PROJECT_ID,
            "fixes_applied": {
                "sql_formatting_fixed": True,
                "customer_data_endpoints": True,
                "security_validation_improved": True
            }
        }
        
        # Ajouter les stats Dataplex si disponibles
        if dataplex_manager and dataplex_manager.is_connected():
            try:
                discovery = dataplex_manager.search_all_accessible_data()
                if discovery["success"]:
                    stats["dataplex_stats"] = {
                        "accessible_datasets": len(discovery["summary"].get("accessible_datasets", [])),
                        "total_tables": discovery["summary"].get("total_tables", 0)
                    }
            except Exception as e:
                stats["dataplex_error"] = str(e)
        
        # Ajouter les stats BigQuery si disponibles
        if bq_manager and bq_manager.is_connected():
            try:
                tables = bq_manager.list_accessible_tables()
                if tables["success"]:
                    stats["bigquery_stats"] = {
                        "total_tables": tables.get("total_count", 0),
                        "accessible_datasets": tables.get("accessible_datasets", [])
                    }
            except Exception as e:
                stats["bigquery_error"] = str(e)
        
        return stats
    
    async def get_help(self):
        """Point d'aide avec documentation API v5.5"""
        help_content = {
            "version": "5.5.0",
            "title": "Sara AI Assistant - Documentation API",
            "description": "Assistant IA avec intégration Catalogue Universel Dataplex et gestion BigQuery CORRIGÉE",
            "corrections_dans_cette_version": [
                "Correction des problèmes de formatage de requête SQL",
                "Résolution des problèmes d'échappement des backticks",
                "Ajout d'endpoints spécifiques pour les données client",
                "Amélioration de la validation de sécurité",
                "Amélioration de la gestion des erreurs"
            ],
            "endpoints": {
                "POST /ask": {
                    "description": "Poser une question à Sara avec contexte Dataplex",
                    "parametres": {
                        "question": "string (requis) - La question à poser"
                    },
                    "reponse": "Analyse IA avec génération de requête SQL si nécessaire"
                },
                "POST /execute": {
                    "description": "Exécuter une requête SQL en attente",
                    "parametres": {
                        "query_id": "string (requis) - ID de la requête à exécuter"
                    },
                    "reponse": "Résultats de requête avec métadonnées Dataplex"
                },
                "GET /get-customer-data": {
                    "description": "Obtenir les données client de la table appropriée",
                    "reponse": "Données client de la table Customer ou users"
                },
                "GET /get-mixedtypes": {
                    "description": "Obtenir les données de la table mixedtypesupdate",
                    "reponse": "Toutes les données de la table mixedtypesupdate"
                },
                "POST /execute-direct": {
                    "description": "Exécuter une requête SQL directement (développement)",
                    "parametres": {
                        "query": "string (requis) - Requête SQL à exécuter"
                    },
                    "reponse": "Résultats d'exécution directe de requête"
                },
                "POST /discover": {
                    "description": "Découvrir les données disponibles via Dataplex",
                    "parametres": {
                        "search_term": "string (optionnel) - Terme de recherche",
                        "dataset": "string (optionnel) - Jeu de données spécifique à explorer"
                    },
                    "reponse": "Métadonnées des tables et jeux de données disponibles"
                },
                "GET /health": "Vérifier l'état de santé du service",
                "GET /dataplex-status": "État de connexion Dataplex",
                "GET /bigquery-status": "État de connexion BigQuery",
                "GET /tables": "Lister toutes les tables accessibles",
                "GET /schema/{dataset}/{table}": "Obtenir le schéma de table",
                "GET /pending": "Lister les requêtes en attente",
                "GET /query-history": "Historique d'exécution des requêtes",
                "GET /stats": "Statistiques système",
                "GET /test-integration": "Test d'intégration complet",
                "GET /test-query": "Tester le formateur de requête corrigé"
            },
            "datasets_accessibles": ["metadata", "sara_dataset"],
            "tables_connues": [
                "metadata.mixedtypesupdate",
                "metadata.Customer (si existe)",
                "sara_dataset.users",
                "sara_dataset.conversation_history",
                "sara_dataset.roles", 
                "sara_dataset.query_history",
                "sara_dataset.audit_logs"
            ],
            "fonctionnalites": [
                "Formatage et exécution de requête SQL CORRIGÉ",
                "Génération automatique de requêtes avec Gemini AI",
                "Exécution sécurisée via BigQuery Enhanced",
                "Découverte de métadonnées via Catalogue Universel Dataplex",
                "Validation de sécurité des jeux de données",
                "Suivi de l'historique des requêtes",
                "Interface RESTful complète",
                "Endpoints spécifiques pour les données client"
            ],
            "utilisation_commune": {
                "obtenir_donnees_client": "GET /get-customer-data",
                "poser_question_donnees": "POST /ask avec question sur vos données",
                "executer_requete_generee": "POST /execute avec query_id de la réponse /ask",
                "execution_sql_directe": "POST /execute-direct avec SQL brut (développement seulement)"
            }
        }
        
        return help_content
    
    async def get_pending_queries(self):
        """Obtenir toutes les requêtes en attente v5.5"""
        pending_list = self.query_service.get_all_pending_queries()
        expired_count = self.query_service.cleanup_expired_queries()
        
        return {
            "pending_queries": pending_list,
            "total_count": len(pending_list),
            "expired_cleaned": expired_count,
            "version": "5.5.0"
        }
    


    