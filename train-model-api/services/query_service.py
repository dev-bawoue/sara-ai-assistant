"""
Service de gestion des requêtes pour Sara AI Assistant
Version 5.5 - Gestion des requêtes en attente et de l'historique
"""
import logging
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from models import PendingQuery
from config import QUERY_TIMEOUT_MINUTES

logger = logging.getLogger(__name__)

class QueryService:
    """Service pour gérer les requêtes en attente et l'historique"""
    
    def __init__(self):
        self.pending_queries: Dict[str, PendingQuery] = {}
    
    def create_pending_query(self, sql_query: str, original_question: str, 
                           explanation: str = "", dataplex_context: Optional[Dict] = None) -> str:
        """Créer une nouvelle requête en attente"""
        query_id = str(uuid.uuid4())[:8]
        
        current_time = datetime.utcnow()
        expires_at = current_time + timedelta(minutes=QUERY_TIMEOUT_MINUTES)
        
        pending_query = PendingQuery(
            query_id=query_id,
            sql_query=sql_query,
            original_question=original_question,
            explanation=explanation,
            created_at=current_time.isoformat(),
            expires_at=expires_at.isoformat(),
            dataplex_context=dataplex_context
        )
        
        self.pending_queries[query_id] = pending_query
        
        logger.info(f"Nouvelle requête en attente créée: {query_id}")
        return query_id
    
    def get_pending_query(self, query_id: str) -> Optional[PendingQuery]:
        """Obtenir une requête en attente par ID"""
        if query_id not in self.pending_queries:
            return None
        
        query = self.pending_queries[query_id]
        
        # Vérifier si la requête a expiré
        if query.is_expired:
            self.remove_pending_query(query_id)
            return None
        
        return query
    
    def remove_pending_query(self, query_id: str) -> bool:
        """Supprimer une requête en attente"""
        if query_id in self.pending_queries:
            del self.pending_queries[query_id]
            logger.info(f"Requête supprimée: {query_id}")
            return True
        return False
    
    def get_all_pending_queries(self) -> List[Dict]:
        """Obtenir toutes les requêtes en attente non expirées"""
        current_time = datetime.utcnow()
        pending_list = []
        
        for query_id, query in self.pending_queries.items():
            if not query.is_expired:
                pending_list.append({
                    "query_id": query_id,
                    "original_question": query.original_question,
                    "sql_query": query.sql_query,
                    "created_at": query.created_at,
                    "expires_at": query.expires_at
                })
        
        return pending_list
    
    def cleanup_expired_queries(self) -> int:
        """Nettoyer les requêtes expirées et retourner le nombre supprimé"""
        expired_keys = []
        
        for query_id, query in self.pending_queries.items():
            if query.is_expired:
                expired_keys.append(query_id)
        
        # Supprimer les requêtes expirées
        for key in expired_keys:
            if key in self.pending_queries:
                del self.pending_queries[key]
        
        if expired_keys:
            logger.info(f"Nettoyage effectué: {len(expired_keys)} requêtes expirées supprimées")
        
        return len(expired_keys)
    
    def get_pending_count(self) -> int:
        """Obtenir le nombre de requêtes en attente"""
        # Nettoyer d'abord les requêtes expirées
        self.cleanup_expired_queries()
        return len(self.pending_queries)
    
    def get_query_stats(self) -> Dict:
        """Obtenir les statistiques des requêtes"""
        total_pending = len(self.pending_queries)
        expired_count = sum(1 for q in self.pending_queries.values() if q.is_expired)
        active_count = total_pending - expired_count
        
        return {
            "total_pending": total_pending,
            "active_pending": active_count,
            "expired_pending": expired_count,
            "timeout_minutes": QUERY_TIMEOUT_MINUTES
        }