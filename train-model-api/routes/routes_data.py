"""
Routes de données spécifiques pour Sara AI Assistant
Version 5.5 - Endpoints pour accès direct aux données
"""
from fastapi import APIRouter, HTTPException
from datetime import datetime
import logging
from typing import Dict, Any
from config import PROJECT_ID

logger = logging.getLogger(__name__)

class DataRoutes:
    """Classe pour gérer les routes de données spécifiques"""
    
    def __init__(self, managers_service, ai_service, query_service):
        self.router = APIRouter()
        self.managers_service = managers_service
        self.ai_service = ai_service
        self.query_service = query_service
        self._setup_routes()
    
    def _setup_routes(self):
        """Configurer toutes les routes de données"""
        self.router.get("/get-customer-data")(self.get_customer_data)
        self.router.get("/get-mixedtypes")(self.get_mixedtypes_data)
        self.router.get("/tables")(self.list_tables)
        self.router.get("/schema/{dataset_id}/{table_id}")(self.get_table_schema)
        self.router.get("/test-query")(self.test_query)
        self.router.get("/test-integration")(self.test_integration)
    
    async def get_customer_data(self):
        """CORRIGÉ: Obtenir les données client de la table appropriée"""
        bq_manager = self.managers_service.get_bigquery_manager()
        
        if not bq_manager:
            return {
                "success": False,
                "error": "Gestionnaire BigQuery Enhanced non disponible"
            }
        
        if not bq_manager.is_connected():
            return {
                "success": False,
                "error": "BigQuery Enhanced non connecté"
            }
        
        try:
            logger.info("Récupération des données client via endpoint dédié")
            
            # Utiliser la méthode spécifique pour les données client
            result = bq_manager.execute_customer_query()
            
            if result["success"]:
                return {
                    "success": True,
                    "message": "Données client récupérées avec succès",
                    "data": result["data"],
                    "row_count": result["row_count"],
                    "execution_time_seconds": result.get("execution_time_seconds", 0),
                    "timestamp": datetime.utcnow().isoformat(),
                    "version": "5.5",
                    "endpoint": "get-customer-data",
                    "query_used": result.get("query", "")
                }
            else:
                return {
                    "success": False,
                    "error": result["error"],
                    "timestamp": datetime.utcnow().isoformat(),
                    "version": "5.5",
                    "suggestion": result.get("suggestion", "Essayez de vérifier les tables disponibles")
                }
                
        except Exception as e:
            logger.error(f"Erreur dans l'endpoint données client: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
                "version": "5.5"
            }
    
    async def get_mixedtypes_data(self):
        """CORRIGÉ: Obtenir les données de la table mixedtypesupdate"""
        bq_manager = self.managers_service.get_bigquery_manager()
        
        if not bq_manager:
            return {
                "success": False,
                "error": "Gestionnaire BigQuery Enhanced non disponible"
            }
        
        if not bq_manager.is_connected():
            return {
                "success": False,
                "error": "BigQuery Enhanced non connecté"
            }
        
        try:
            logger.info("Récupération des données mixedtypesupdate via endpoint dédié")
            
            # Utiliser la méthode spécifique qui contourne la sécurité
            result = bq_manager.execute_mixedtypes_query()
            
            if result["success"]:
                return {
                    "success": True,
                    "message": "Données récupérées avec succès depuis mixedtypesupdate",
                    "data": result["data"],
                    "row_count": result["row_count"],
                    "execution_time_seconds": result.get("execution_time_seconds", 0),
                    "timestamp": datetime.utcnow().isoformat(),
                    "version": "5.5",
                    "endpoint": "get-mixedtypes"
                }
            else:
                return {
                    "success": False,
                    "error": result["error"],
                    "timestamp": datetime.utcnow().isoformat(),
                    "version": "5.5"
                }
                
        except Exception as e:
            logger.error(f"Erreur dans l'endpoint mixedtypes: {e}")
            return {
                "success": False,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat(),
                "version": "5.5"
            }
    
    async def list_tables(self):
        """Lister toutes les tables accessibles v5.5"""
        bq_manager = self.managers_service.get_bigquery_manager()
        
        if not bq_manager:
            return {"success": False, "error": "Gestionnaire BigQuery Enhanced non disponible"}
        
        if not bq_manager.is_connected():
            return {"success": False, "error": "BigQuery Enhanced non connecté"}
        
        result = bq_manager.list_accessible_tables()
        result["version"] = "5.5.0"
        return result
    
    async def get_table_schema(self, dataset_id: str, table_id: str):
        """Obtenir le schéma détaillé d'une table v5.5"""
        bq_manager = self.managers_service.get_bigquery_manager()
        dataplex_manager = self.managers_service.get_dataplex_manager()
        
        if not bq_manager:
            return {"success": False, "error": "Gestionnaire BigQuery Enhanced non disponible"}
        
        if not bq_manager.is_connected():
            return {"success": False, "error": "BigQuery Enhanced non connecté"}
        
        result = bq_manager.get_table_schema(dataset_id, table_id)
        result["version"] = "5.5.0"
        
        # Ajouter les métadonnées Dataplex si disponibles
        if dataplex_manager and dataplex_manager.is_connected():
            try:
                full_table_name = f"{PROJECT_ID}.{dataset_id}.{table_id}"
                dataplex_metadata = dataplex_manager.get_table_metadata(full_table_name)
                result["dataplex_metadata"] = dataplex_metadata
            except Exception as e:
                logger.warning(f"Impossible de récupérer les métadonnées Dataplex: {e}")
        
        return result
    
    async def test_query(self):
        """Tester l'exécution de requête avec le formateur corrigé"""
        bq_manager = self.managers_service.get_bigquery_manager()
        
        if not bq_manager or not bq_manager.is_connected():
            return {
                "success": False,
                "error": "BigQuery Enhanced non disponible ou connecté"
            }
        
        # Tester la requête problématique qui échouait
        test_query = "SELECT * FROM `precise-equator-274319.metadata.mixedtypesupdate` LIMIT 10"
        
        result = bq_manager.execute_query(test_query, bypass_security=True)
        
        return {
            "test_query": test_query,
            "result": result,
            "timestamp": datetime.utcnow().isoformat(),
            "version": "5.5.0"
        }
    
    async def test_integration(self):
        """Test d'intégration complet Dataplex + BigQuery v5.5"""
        test_results = {
            "version": "5.5.0",
            "timestamp": datetime.utcnow().isoformat(),
            "tests": {}
        }
        
        # Utiliser le service des gestionnaires pour les tests
        connection_tests = self.managers_service.test_connections()
        test_results["tests"] = connection_tests["tests"]
        
        # Statut d'intégration complète
        dataplex_ok = self.managers_service.is_dataplex_connected()
        bq_ok = self.managers_service.is_bigquery_connected()
        
        test_results["integration_status"] = {
            "full_integration": dataplex_ok and bq_ok,
            "partial_integration": dataplex_ok or bq_ok,
            "no_integration": not (dataplex_ok or bq_ok)
        }
        
        return test_results