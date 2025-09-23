"""
Service d'intelligence artificielle pour Sara AI Assistant
Version 5.5 - Service unifié pour Gemini AI
"""
import logging
import re
from typing import Optional, Dict, Any
from datetime import datetime
from config import GOOGLE_API_KEY

logger = logging.getLogger(__name__)

class AIService:
    """Service pour gérer l'intégration avec Gemini AI"""
    
    def __init__(self):
        self.model = None
        self.genai = None
        self._initialize_ai()
    
    def _initialize_ai(self):
        """Initialiser la connexion avec Gemini AI"""
        logger.info("Initialisation du service IA Gemini...")
        
        try:
            import google.generativeai as genai
            logger.info("Import de Google Generative AI réussi")
            
            self.genai = genai
            
            if GOOGLE_API_KEY:
                try:
                    genai.configure(api_key=GOOGLE_API_KEY)
                    self.model = genai.GenerativeModel('gemini-1.5-flash')
                    logger.info("Gemini connecté avec succès!")
                except Exception as e:
                    logger.error(f"Échec de connexion à Gemini: {e}")
                    self.model = None
            else:
                logger.warning("GOOGLE_API_KEY non trouvé - fonctionnalités IA limitées")
                self.model = None
                
        except ImportError:
            logger.error("google-generativeai non installé. Exécutez: pip install google-generativeai")
            self.model = None
            self.genai = None
    
    def is_connected(self) -> bool:
        """Vérifier si Gemini AI est connecté"""
        return self.model is not None
    
    def create_enhanced_ai_prompt(self, user_question: str, dataplex_context: Optional[Dict] = None) -> str:
        """Créer un prompt IA amélioré avec contexte Dataplex pour l'analyse de questions"""
        context_info = ""
        if dataplex_context and dataplex_context.get("success"):
            available_datasets = dataplex_context.get("summary", {}).get("accessible_datasets", [])
            total_tables = dataplex_context.get("summary", {}).get("total_tables", 0)
            context_info = f"""
CONTEXTE DATAPLEX DISPONIBLE:
- Datasets accessibles: {', '.join(available_datasets)}
- Total des tables disponibles: {total_tables}
- Données découvertes via Catalogue Universel

"""
        
        return f"""
{context_info}QUESTION UTILISATEUR: "{user_question}"

Analysez cette question et déterminez si elle nécessite un accès à la base de données ou s'il s'agit d'une conversation générale.

RÉPONDEZ EXACTEMENT DANS CE FORMAT:

Si la question concerne des données/requêtes de base de données (comme "montrer les utilisateurs", "lister tout", "compter", "trouver", "combien", "obtenir des données", "explorer", "découvrir", "données client", etc.):

IS_DATA_QUERY: yes
SQL_QUERY: [Écrivez une requête BigQuery SQL complète et valide]
EXPLANATION: [Expliquez en une phrase ce que fait la requête]

Si c'est une question générale (salutations, comment ça va, divertissement, non liée aux données):

IS_DATA_QUERY: no  
RESPONSE: [Votre réponse amicale en tant que Sara]

RÈGLES POUR LES REQUÊTES:
- Utilisez SEULEMENT ces datasets: metadata, sara_dataset
- Utilisez la syntaxe BigQuery Standard SQL
- Pour les comparaisons de dates, utilisez DATE(): DATE('2023-01-01')
- Pour les valeurs booléennes, utilisez TRUE/FALSE
- Ajoutez toujours LIMIT (max 1000) sauf si l'utilisateur spécifie autre chose
- Utilisez des guillemets simples pour les chaînes
- Format complet: `precise-equator-274319.nom_dataset.nom_table`

TABLES DISPONIBLES (utilisez Dataplex pour plus d'infos):
- metadata.mixedtypesupdate (types de données mixtes)
- metadata.Customer (si existe - données client)
- sara_dataset.users (informations utilisateur)
- sara_dataset.conversation_history (historique des chats)
- sara_dataset.roles (rôles utilisateur)
- sara_dataset.query_history (journaux des requêtes)
- sara_dataset.audit_logs (journaux système)

N'UTILISEZ PAS le format JSON. Utilisez exactement le format texte montré ci-dessus.
"""
    
    def extract_ai_response(self, ai_response: str) -> Dict[str, Any]:
        """Extraire les informations structurées de la réponse IA"""
        try:
            clean_response = ai_response.strip()
            
            if "IS_DATA_QUERY: yes" in clean_response:
                sql_match = re.search(r'SQL_QUERY:\s*(.*?)(?=EXPLANATION:|$)', clean_response, re.DOTALL)
                explanation_match = re.search(r'EXPLANATION:\s*(.*?)$', clean_response, re.DOTALL)
                
                sql_query = sql_match.group(1).strip() if sql_match else ""
                explanation = explanation_match.group(1).strip() if explanation_match else "Requête générée"
                
                sql_query = sql_query.strip().strip('"').strip()
                explanation = explanation.strip().strip('"').strip()
                
                return {
                    "is_data_query": True,
                    "sql_query": sql_query,
                    "explanation": explanation,
                    "response": explanation
                }
            else:
                response_match = re.search(r'RESPONSE:\s*(.*)', clean_response, re.DOTALL)
                response_text = response_match.group(1).strip() if response_match else clean_response
                response_text = response_text.strip().strip('"').strip()
                
                return {
                    "is_data_query": False,
                    "response": response_text
                }
        
        except Exception as e:
            logger.error(f"Erreur lors de l'analyse de la réponse IA: {e}")
            return {
                "is_data_query": False,
                "response": f"J'ai du mal à comprendre votre question. Pourriez-vous la reformuler? (Erreur: {str(e)})"
            }
    
    def chat_with_gemini(self, message: str, dataplex_context: Optional[Dict] = None) -> str:
        """Communiquer avec Gemini pour analyser la question utilisateur avec contexte Dataplex"""
        if not self.model:
            return "Désolé, Gemini AI n'est pas disponible. Veuillez configurer GOOGLE_API_KEY."
        
        try:
            prompt = self.create_enhanced_ai_prompt(message, dataplex_context)
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            logger.error(f"Erreur API Gemini: {e}")
            return f"Désolé, j'ai des difficultés à traiter votre demande. Veuillez réessayer. (Erreur: {str(e)})"
    
    def get_ai_status(self) -> Dict[str, Any]:
        """Obtenir le statut détaillé du service IA"""
        status = {
            "connected": self.is_connected(),
            "service_name": "Gemini AI",
            "version": "5.5.0",
            "timestamp": datetime.utcnow().isoformat()
        }
        
        if self.model:
            status.update({
                "model_name": "gemini-1.5-flash",
                "api_configured": True,
                "last_check": datetime.utcnow().isoformat()
            })
        else:
            status.update({
                "error_message": "Modèle non initialisé ou clé API manquante",
                "api_configured": bool(GOOGLE_API_KEY),
                "suggestions": [
                    "Vérifiez que GOOGLE_API_KEY est configuré",
                    "Vérifiez que google-generativeai est installé",
                    "Vérifiez la validité de la clé API"
                ]
            })
        
        return status
    
    def test_ai_connection(self) -> Dict[str, Any]:
        """Tester la connexion IA avec une requête simple"""
        test_result = {
            "test_name": "Gemini AI Connection Test",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "5.5.0"
        }
        
        if not self.is_connected():
            test_result.update({
                "success": False,
                "error": "Service IA non connecté",
                "details": self.get_ai_status()
            })
            return test_result
        
        try:
            # Test simple
            test_message = "Dis bonjour à Sara AI v5.5"
            response = self.chat_with_gemini(test_message)
            
            test_result.update({
                "success": True,
                "test_message": test_message,
                "ai_response": response[:200] + "..." if len(response) > 200 else response,
                "response_length": len(response)
            })
            
        except Exception as e:
            test_result.update({
                "success": False,
                "error": str(e),
                "test_message": test_message
            })
        
        return test_result
    
    def analyze_query_intent(self, user_question: str) -> Dict[str, Any]:
        """Analyser l'intention de la question utilisateur sans contexte externe"""
        if not self.is_connected():
            return {
                "intent": "unknown",
                "confidence": 0.0,
                "error": "Service IA non disponible"
            }
        
        try:
            analysis_prompt = f"""
Analysez cette question et déterminez son intention:
QUESTION: "{user_question}"

Répondez avec:
INTENT: [data_query|general_chat|help_request|greeting]
CONFIDENCE: [0.0-1.0]
REASON: [Brève explication]
"""
            
            response = self.model.generate_content(analysis_prompt)
            response_text = response.text.strip()
            
            # Extraire les informations
            intent_match = re.search(r'INTENT:\s*(\w+)', response_text)
            confidence_match = re.search(r'CONFIDENCE:\s*([\d.]+)', response_text)
            reason_match = re.search(r'REASON:\s*(.*)', response_text)
            
            return {
                "intent": intent_match.group(1) if intent_match else "unknown",
                "confidence": float(confidence_match.group(1)) if confidence_match else 0.0,
                "reason": reason_match.group(1).strip() if reason_match else "",
                "raw_response": response_text
            }
            
        except Exception as e:
            logger.error(f"Erreur lors de l'analyse d'intention: {e}")
            return {
                "intent": "error",
                "confidence": 0.0,
                "error": str(e)
            }
    
    def refresh_connection(self) -> Dict[str, Any]:
        """Actualiser la connexion IA"""
        logger.info("Actualisation de la connexion IA...")
        
        old_status = self.is_connected()
        
        # Réinitialiser la connexion
        self._initialize_ai()
        
        new_status = self.is_connected()
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "version": "5.5.0",
            "refresh_result": {
                "before": old_status,
                "after": new_status,
                "changed": old_status != new_status,
                "success": new_status
            },
            "current_status": self.get_ai_status()
        }
    
    def get_supported_languages(self) -> Dict[str, Any]:
        """Obtenir la liste des langues supportées par le service IA"""
        return {
            "primary_language": "français",
            "supported_languages": [
                "français",
                "anglais", 
                "espagnol",
                "allemand",
                "italien"
            ],
            "note": "Gemini supporte de nombreuses langues, mais Sara AI est optimisée pour le français",
            "version": "5.5.0"
        }