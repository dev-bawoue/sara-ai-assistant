"""
Service de gestion des gestionnaires de données pour Sara AI Assistant
Version 5.5 - Service unifié pour Dataplex et BigQuery
"""
import logging
from typing import Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

class ManagersService:
    """Service pour gérer tous les gestionnaires de données (Dataplex et BigQuery)"""
    
    def __init__(self):
        self.dataplex_manager = None
        self.enhanced_bq_manager = None
        self._initialize_managers()
    
    def _initialize_managers(self):
        """Initialiser tous les gestionnaires de données"""
        logger.info("Initialisation des gestionnaires de données...")
        
        # Initialiser le gestionnaire Dataplex
        self._initialize_dataplex()
        
        # Initialiser le gestionnaire BigQuery Enhanced
        self._initialize_bigquery()
        
        logger.info("Gestionnaires de données initialisés")
    
    def _initialize_dataplex(self):
        """Initialiser le gestionnaire Dataplex"""
        try:
            from dataplex_manager import DataplexCatalogManager
            logger.info("Import du gestionnaire Dataplex réussi")
            
            self.dataplex_manager = DataplexCatalogManager()
            logger.info(f"Gestionnaire Dataplex créé. Connecté: {self.dataplex_manager.is_connected()}")
            
        except ImportError as e:
            logger.error(f"Erreur d'import du gestionnaire Dataplex: {e}")
            self.dataplex_manager = None
        except Exception as e:
            logger.error(f"Échec de création du gestionnaire Dataplex: {e}")
            self.dataplex_manager = None
    
    def _initialize_bigquery(self):
        """Initialiser le gestionnaire BigQuery Enhanced"""
        try:
            from enhanced_bigquery_manager import EnhancedBigQueryManager
            logger.info("Import du gestionnaire BigQuery Enhanced réussi")
            
            # Passer le gestionnaire Dataplex au gestionnaire BigQuery
            self.enhanced_bq_manager = EnhancedBigQueryManager(self.dataplex_manager)
            logger.info(f"Gestionnaire BigQuery Enhanced créé. Connecté: {self.enhanced_bq_manager.is_connected()}")
            
        except ImportError as e:
            logger.error(f"Erreur d'import du gestionnaire BigQuery Enhanced: {e}")
            self.enhanced_bq_manager = None
        except Exception as e:
            logger.error(f"Échec de création du gestionnaire BigQuery Enhanced: {e}")
            self.enhanced_bq_manager = None
    
    def is_dataplex_connected(self) -> bool:
        """Vérifier si Dataplex est connecté"""
        return self.dataplex_manager is not None and self.dataplex_manager.is_connected()
    
    def is_bigquery_connected(self) -> bool:
        """Vérifier si BigQuery Enhanced est connecté"""
        return self.enhanced_bq_manager is not None and self.enhanced_bq_manager.is_connected()
    
    def get_dataplex_manager(self):
        """Obtenir le gestionnaire Dataplex"""
        return self.dataplex_manager
    
    def get_bigquery_manager(self):
        """Obtenir le gestionnaire BigQuery Enhanced"""
        return self.enhanced_bq_manager
    
    def get_connection_status(self) -> Dict[str, Any]:
        """Obtenir le statut de connexion de tous les gestionnaires"""
        return {
            "dataplex": {
                "available": self.dataplex_manager is not None,
                "connected": self.is_dataplex_connected(),
                "manager_type": "DataplexCatalogManager" if self.dataplex_manager else None
            },
            "bigquery": {
                "available": self.enhanced_bq_manager is not None,
                "connected": self.is_bigquery_connected(),
                "manager_type": "EnhancedBigQueryManager" if self.enhanced_bq_manager else None
            },
            "timestamp": datetime.utcnow().isoformat(),
            "version": "5.5.0"
        }
    
    def test_connections(self) -> Dict[str, Any]:
        """Tester toutes les connexions des gestionnaires"""
        test_results = {
            "version": "5.5.0",
            "timestamp": datetime.utcnow().isoformat(),
            "tests": {}
        }
        
        # Test Dataplex
        if self.dataplex_manager:
            test_results["tests"]["dataplex"] = {
                "available": True,
                "connected": self.dataplex_manager.is_connected(),
                "status": "OK" if self.dataplex_manager.is_connected() else "Failed"
            }
            
            if self.dataplex_manager.is_connected():
                try:
                    discovery = self.dataplex_manager.search_all_accessible_data()
                    test_results["tests"]["dataplex"]["discovery_test"] = discovery["success"]
                    if discovery["success"]:
                        test_results["tests"]["dataplex"]["datasets_found"] = len(discovery["summary"].get("accessible_datasets", []))
                except Exception as e:
                    test_results["tests"]["dataplex"]["discovery_error"] = str(e)
        else:
            test_results["tests"]["dataplex"] = {
                "available": False,
                "error": "Gestionnaire non initialisé"
            }
        
        # Test BigQuery Enhanced
        if self.enhanced_bq_manager:
            test_results["tests"]["bigquery"] = {
                "available": True,
                "connected": self.enhanced_bq_manager.is_connected(),
                "status": "OK" if self.enhanced_bq_manager.is_connected() else "Failed"
            }
            
            if self.enhanced_bq_manager.is_connected():
                try:
                    test_query = "SELECT 'Sara AI v5.5 Test' as message, CURRENT_TIMESTAMP() as timestamp"
                    result = self.enhanced_bq_manager.execute_query(test_query)
                    test_results["tests"]["bigquery"]["query_test"] = result["success"]
                    if result["success"]:
                        test_results["tests"]["bigquery"]["test_data"] = result["data"]
                except Exception as e:
                    test_results["tests"]["bigquery"]["query_error"] = str(e)
        else:
            test_results["tests"]["bigquery"] = {
                "available": False,
                "error": "Gestionnaire non initialisé"
            }
        
        return test_results
    
    def get_available_datasets(self) -> Dict[str, Any]:
        """Obtenir la liste de tous les datasets disponibles"""
        datasets = {
            "dataplex_datasets": [],
            "bigquery_datasets": [],
            "timestamp": datetime.utcnow().isoformat(),
            "version": "5.5.0"
        }
        
        # Datasets via Dataplex
        if self.is_dataplex_connected():
            try:
                discovery = self.dataplex_manager.search_all_accessible_data()
                if discovery["success"]:
                    datasets["dataplex_datasets"] = discovery["summary"].get("accessible_datasets", [])
            except Exception as e:
                datasets["dataplex_error"] = str(e)
        
        # Datasets via BigQuery
        if self.is_bigquery_connected():
            try:
                tables = self.enhanced_bq_manager.list_accessible_tables()
                if tables["success"]:
                    datasets["bigquery_datasets"] = tables.get("accessible_datasets", [])
            except Exception as e:
                datasets["bigquery_error"] = str(e)
        
        return datasets
    
    def execute_customer_data_query(self) -> Dict[str, Any]:
        """Exécuter une requête spécifique pour obtenir les données client"""
        if not self.is_bigquery_connected():
            return {
                "success": False,
                "error": "BigQuery Enhanced non connecté",
                "suggestion": "Vérifiez la configuration de BigQuery"
            }
        
        try:
            return self.enhanced_bq_manager.execute_customer_query()
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de la requête client: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def execute_mixedtypes_query(self) -> Dict[str, Any]:
        """Exécuter une requête spécifique pour obtenir les données mixedtypes"""
        if not self.is_bigquery_connected():
            return {
                "success": False,
                "error": "BigQuery Enhanced non connecté",
                "suggestion": "Vérifiez la configuration de BigQuery"
            }
        
        try:
            return self.enhanced_bq_manager.execute_mixedtypes_query()
        except Exception as e:
            logger.error(f"Erreur lors de l'exécution de la requête mixedtypes: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_table_info(self, dataset_id: str, table_id: str) -> Dict[str, Any]:
        """Obtenir des informations détaillées sur une table"""
        info = {
            "dataset_id": dataset_id,
            "table_id": table_id,
            "timestamp": datetime.utcnow().isoformat(),
            "version": "5.5.0"
        }
        
        # Informations BigQuery
        if self.is_bigquery_connected():
            try:
                schema_info = self.enhanced_bq_manager.get_table_schema(dataset_id, table_id)
                info["bigquery_schema"] = schema_info
            except Exception as e:
                info["bigquery_error"] = str(e)
        
        # Métadonnées Dataplex
        if self.is_dataplex_connected():
            try:
                from config import PROJECT_ID
                full_table_name = f"{PROJECT_ID}.{dataset_id}.{table_id}"
                dataplex_metadata = self.dataplex_manager.get_table_metadata(full_table_name)
                info["dataplex_metadata"] = dataplex_metadata
            except Exception as e:
                info["dataplex_error"] = str(e)
        
        return info
    
    def refresh_connections(self) -> Dict[str, Any]:
        """Actualiser toutes les connexions"""
        logger.info("Actualisation des connexions des gestionnaires...")
        
        refresh_results = {
            "timestamp": datetime.utcnow().isoformat(),
            "version": "5.5.0",
            "results": {}
        }
        
        # Réinitialiser les gestionnaires
        old_dataplex_status = self.is_dataplex_connected()
        old_bq_status = self.is_bigquery_connected()
        
        self._initialize_managers()
        
        new_dataplex_status = self.is_dataplex_connected()
        new_bq_status = self.is_bigquery_connected()
        
        refresh_results["results"] = {
            "dataplex": {
                "before": old_dataplex_status,
                "after": new_dataplex_status,
                "changed": old_dataplex_status != new_dataplex_status
            },
            "bigquery": {
                "before": old_bq_status,
                "after": new_bq_status,
                "changed": old_bq_status != new_bq_status
            }
        }
        
        logger.info("Actualisation des connexions terminée")
        return refresh_results