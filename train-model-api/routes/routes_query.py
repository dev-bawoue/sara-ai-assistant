"""
Routes de gestion des requêtes pour Sara AI Assistant  
Version 5.5 - Routes pour chat, exécution et découverte
"""

from fastapi import APIRouter, HTTPException, Query
from datetime import datetime
import logging
from typing import Dict, Any
from models import ChatRequest, ExecuteRequest, DirectQueryRequest, DataDiscoveryRequest
from config import PROJECT_ID

logger = logging.getLogger(__name__)

class QueryRoutes:
    """Classe pour gérer les routes de requêtes"""
    
    def __init__(self, managers_service, ai_service, query_service):
        self.router = APIRouter()
        self.managers_service = managers_service
        self.ai_service = ai_service
        self.query_service = query_service
        self._setup_routes()
    
    def _setup_routes(self):
        """Configurer toutes les routes de requêtes"""
        self.router.post("/ask")(self.ask_sara)
        self.router.post("/execute")(self.execute_query)
        self.router.post("/execute-direct")(self.execute_direct_query)
        self.router.post("/discover")(self.discover_data)
        self.router.get("/query-history")(self.get_query_history)
    
    async def ask_sara(self, request: ChatRequest):
        """Point d'entrée principal v5.5: Poser une question à Sara avec contexte Dataplex"""
        user_question = request.question.strip()
        
        if not user_question:
            raise HTTPException(status_code=400, detail="La question ne peut pas être vide")
        
        logger.info(f"Question utilisateur v5.5: {user_question}")
        
        # Obtenir le contexte Dataplex si disponible
        dataplex_context = None
        dataplex_manager = self.managers_service.get_dataplex_manager()
        
        if dataplex_manager and dataplex_manager.is_connected():
            try:
                dataplex_context = dataplex_manager.search_all_accessible_data()
                logger.info("Contexte Dataplex récupéré avec succès")
            except Exception as e:
                logger.warning(f"Erreur lors de la récupération du contexte Dataplex: {e}")
        
        # Obtenir la réponse IA avec contexte
        ai_response = self.ai_service.chat_with_gemini(user_question, dataplex_context)
        logger.info(f"Réponse IA v5.5: {ai_response}")
        
        parsed = self.ai_service.extract_ai_response(ai_response)
        logger.info(f"Réponse analysée v5.5: {parsed}")
        
        response_data = {
            "question": user_question,
            "timestamp": datetime.utcnow().isoformat(),
            "version": "5.5.0",
            "sara_says": parsed["response"],
            "dataplex_context_available": dataplex_context is not None
        }
        
        # Si c'est une requête de données, ajouter les options d'exécution
        if parsed["is_data_query"]:
            query_id = self.query_service.create_pending_query(
                sql_query=parsed["sql_query"],
                original_question=user_question,
                explanation=parsed.get("explanation", ""),
                dataplex_context=dataplex_context
            )
            
            # Vérifier le statut du service
            dataplex_connected = self.managers_service.is_dataplex_connected()
            bq_connected = self.managers_service.is_bigquery_connected()
            
            response_data.update({
                "type": "data_query",
                "query_id": query_id,
                "sql_query": parsed["sql_query"],
                "needs_confirmation": True,
                "services_status": {
                    "dataplex_available": dataplex_connected,
                    "bigquery_available": bq_connected
                }
            })
            
            if bq_connected:
                context_msg = " avec métadonnées Dataplex" if dataplex_connected else ""
                response_data["message"] = f"{parsed['response']}\n\n**Requête SQL Générée{context_msg}:**\n```sql\n{parsed['sql_query']}\n```\n\nDois-je exécuter cette requête pour obtenir vos données?"
            else:
                response_data["message"] = f"{parsed['response']}\n\n**Requête SQL Générée:**\n```sql\n{parsed['sql_query']}\n```\n\nAttention: **BigQuery Non Connecté**: Veuillez d'abord configurer l'authentification."
        else:
            response_data.update({
                "type": "general_response",
                "needs_confirmation": False
            })
        
        return response_data
    
    async def execute_query(self, request: ExecuteRequest):
        """Exécuter une requête en attente avec contexte Dataplex v5.5"""
        query_id = request.query_id
        
        query_info = self.query_service.get_pending_query(query_id)
        if not query_info:
            raise HTTPException(
                status_code=404, 
                detail=f"ID de requête '{query_id}' introuvable ou expiré"
            )
        
        response_data = {
            "query_id": query_id,
            "original_question": query_info.original_question,
            "sql_query": query_info.sql_query,
            "timestamp": datetime.utcnow().isoformat(),
            "version": "5.5.0"
        }
        
        # Vérifier la disponibilité de BigQuery Enhanced
        bq_manager = self.managers_service.get_bigquery_manager()
        
        if not bq_manager:
            response_data.update({
                "success": False,
                "error": "Manager BigQuery Enhanced non disponible",
                "sara_says": "J'ai des difficultés à accéder au service BigQuery Enhanced.",
                "data": []
            })
        elif not bq_manager.is_connected():
            response_data.update({
                "success": False,
                "error": "BigQuery Enhanced non connecté",
                "sara_says": "Je dois d'abord me connecter à BigQuery Enhanced.",
                "data": []
            })
        else:
            # Exécuter la requête avec contexte Dataplex
            logger.info(f"Exécution de requête Enhanced v5.5: {query_info.sql_query}")
            result = bq_manager.execute_query(query_info.sql_query, use_dataplex_context=True)
            
            if result["success"]:
                response_data.update({
                    "success": True,
                    "data": result["data"],
                    "row_count": result["row_count"],
                    "execution_time_seconds": result.get("execution_time_seconds", 0),
                    "job_id": result.get("job_id", ""),
                    "dataplex_context": result.get("dataplex_context", {}),
                    "sara_says": f"Parfait! J'ai exécuté votre requête avec Sara AI v5.5 et trouvé **{result['row_count']} résultat(s)**.",
                    "execution_time": datetime.utcnow().isoformat()
                })
            else:
                error_msg = result["error"]
                response_data.update({
                    "success": False,
                    "error": error_msg,
                    "sara_says": f"Désolé, j'ai rencontré une erreur lors de l'exécution de votre requête: {error_msg}",
                    "data": []
                })
        
        # Nettoyage - supprimer des requêtes en attente
        self.query_service.remove_pending_query(query_id)
        
        return response_data
    
    async def execute_direct_query(self, request: DirectQueryRequest):
        """CORRIGÉ: Exécuter une requête SQL directement (mode développement)"""
        bq_manager = self.managers_service.get_bigquery_manager()
        
        if not bq_manager:
            return {
                "success": False,
                "error": "Manager BigQuery Enhanced non disponible"
            }
        
        if not bq_manager.is_connected():
            return {
                "success": False,
                "error": "BigQuery Enhanced non connecté"
            }
        
        query = request.query.strip()
        if not query:
            raise HTTPException(status_code=400, detail="Requête SQL requise")
        
        try:
            logger.info(f"Exécution directe: {query[:100]}...")
            
            # Exécuter avec contournement de sécurité pour le développement
            result = bq_manager.execute_query(query, bypass_security=True)
            
            return {
                "success": result["success"],
                "data": result.get("data", []),
                "row_count": result.get("row_count", 0),
                "error": result.get("error"),
                "query": query,
                "original_query": result.get("original_query", query),
                "execution_time_seconds": result.get("execution_time_seconds", 0),
                "timestamp": datetime.utcnow().isoformat(),
                "version": "5.5",
                "mode": "direct_execution"
            }
            
        except Exception as e:
            logger.error(f"Erreur d'exécution directe: {e}")
            return {
                "success": False,
                "error": str(e),
                "query": query,
                "timestamp": datetime.utcnow().isoformat(),
                "version": "5.5"
            }
    
    async def discover_data(self, request: DataDiscoveryRequest):
        """Point de découverte de données via Dataplex v5.5"""
        dataplex_manager = self.managers_service.get_dataplex_manager()
        
        if not dataplex_manager:
            return {
                "success": False,
                "error": "Manager Dataplex non disponible"
            }
        
        if not dataplex_manager.is_connected():
            return {
                "success": False,
                "error": "Dataplex non connecté"
            }
        
        try:
            if request.dataset:
                # Recherche dans un jeu de données spécifique
                result = dataplex_manager.search_tables_in_dataset(request.dataset)
                return {
                    "success": True,
                    "search_type": "dataset_specific",
                    "dataset": request.dataset,
                    "result": result,
                    "version": "5.5.0"
                }
            else:
                # Recherche globale
                result = dataplex_manager.search_all_accessible_data()
                return {
                    "success": True,
                    "search_type": "global_discovery",
                    "result": result,
                    "version": "5.5.0"
                }
                
        except Exception as e:
            logger.error(f"Erreur de découverte de données: {e}")
            return {
                "success": False,
                "error": str(e),
                "version": "5.5.0"
            }
    
    async def get_query_history(self, limit: int = Query(10, ge=1, le=100)):
        """Obtenir l'historique des requêtes exécutées v5.5"""
        bq_manager = self.managers_service.get_bigquery_manager()
        
        if not bq_manager or not bq_manager.is_connected():
            return {
                "success": False,
                "error": "BigQuery Enhanced non connecté",
                "history": []
            }
        
        try:
            # Requête pour obtenir l'historique de la table query_history
            query = f"""
            SELECT query_id, original_question, sql_query, executed_at, row_count, execution_time_seconds
            FROM `{PROJECT_ID}.sara_dataset.query_history`
            ORDER BY executed_at DESC
            LIMIT {limit}
            """
            
            result = bq_manager.execute_query(query, use_dataplex_context=False)
            
            if result["success"]:
                return {
                    "success": True,
                    "history": result["data"],
                    "count": len(result["data"]),
                    "version": "5.5.0"
                }
            else:
                return {
                    "success": False,
                    "error": result["error"],
                    "history": [],
                    "version": "5.5.0"
                }
                
        except Exception as e:
            logger.error(f"Erreur lors de la récupération de l'historique: {e}")
            return {
                "success": False,
                "error": str(e),
                "history": [],
                "version": "5.5.0"
            }