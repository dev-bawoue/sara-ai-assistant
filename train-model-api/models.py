"""
Modèles Pydantic pour Sara AI Assistant
Version 5.5 - Modèles de données pour les requêtes et réponses
"""
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from datetime import datetime

class ChatRequest(BaseModel):
    """Modèle pour les requêtes de chat"""
    question: str
    
    class Config:
        schema_extra = {
            "example": {
                "question": "Montrez-moi tous les utilisateurs de la table"
            }
        }

class ExecuteRequest(BaseModel):
    """Modèle pour l'exécution de requêtes SQL"""
    query_id: str
    
    class Config:
        schema_extra = {
            "example": {
                "query_id": "abc123de"
            }
        }

class DirectQueryRequest(BaseModel):
    """Modèle pour l'exécution directe de requêtes"""
    query: str
    
    class Config:
        schema_extra = {
            "example": {
                "query": "SELECT * FROM `precise-equator-274319.metadata.mixedtypesupdate` LIMIT 10"
            }
        }

class DataDiscoveryRequest(BaseModel):
    """Modèle pour la découverte de données"""
    search_term: Optional[str] = None
    dataset: Optional[str] = None
    
    class Config:
        schema_extra = {
            "example": {
                "search_term": "user",
                "dataset": "sara_dataset"
            }
        }

class PendingQuery(BaseModel):
    """Modèle pour une requête en attente"""
    query_id: str
    sql_query: str
    original_question: str
    explanation: str
    created_at: str
    expires_at: str
    dataplex_context: Optional[Dict[str, Any]] = None
    
    @property
    def is_expired(self) -> bool:
        """Vérifier si la requête a expiré"""
        try:
            expires = datetime.fromisoformat(self.expires_at)
            return datetime.utcnow() > expires
        except:
            return True

class QueryResult(BaseModel):
    """Modèle pour les résultats de requête"""
    success: bool
    data: Optional[List[Dict[str, Any]]] = None
    row_count: int = 0
    error: Optional[str] = None
    execution_time_seconds: Optional[float] = None
    job_id: Optional[str] = None
    query: Optional[str] = None
    
class ServiceStatus(BaseModel):
    """Modèle pour le statut des services"""
    connected: bool
    service_name: str
    version: str = "5.5.0"
    last_check: Optional[str] = None
    error_message: Optional[str] = None
    
class ChatResponse(BaseModel):
    """Modèle pour les réponses de chat"""
    question: str
    sara_says: str
    type: str  # "general_response" ou "data_query"
    timestamp: str
    version: str = "5.5.0"
    needs_confirmation: bool = False
    query_id: Optional[str] = None
    sql_query: Optional[str] = None
    dataplex_context_available: bool = False