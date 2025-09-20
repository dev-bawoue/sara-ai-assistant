"""
Sara AI Assistant - Complete Main FastAPI Application with Fixed SQL Handling
Version 5.5 - Fixed query formatting and added specific data endpoints
"""

from fastapi import FastAPI, HTTPException, Query, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
import os
from datetime import datetime, timedelta
import sys
import uuid
import re
import json
import logging

# Logging configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# FastAPI application configuration
app = FastAPI(
    title="Sara AI Assistant", 
    version="5.5.0",
    description="AI Assistant with fixed BigQuery and Dataplex Universal Catalog access"
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:8000",
        "https://sara-frontend-1024279616298.us-east1.run.app",
        "https://sara-api-update-1024279616298.us-east1.run.app",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Environment configuration
PROJECT_ID = "precise-equator-274319"
DATAPLEX_LOCATION = "us-central1"
ENVIRONMENT = "production"
GOOGLE_API_KEY = "AIzaSyDXO_dwAeQ0RfpX6FgrZjyCz_8q7UHPmqA"

# Import managers after environment variable configuration
try:
    from dataplex_manager import DataplexCatalogManager
    logger.info("✅ Dataplex manager import successful")
    
    # Initialize Dataplex manager
    logger.info("🚀 Creating global Dataplex Manager instance...")
    dataplex_manager = DataplexCatalogManager()
    logger.info(f"✅ Dataplex Manager initialized. Connected: {dataplex_manager.is_connected()}")
except ImportError as e:
    logger.error(f"❌ Dataplex manager import error: {e}")
    dataplex_manager = None
except Exception as e:
    logger.error(f"❌ Failed to create Dataplex manager: {e}")
    dataplex_manager = None

try:
    # Import the FIXED BigQuery manager
    from enhanced_bigquery_manager import EnhancedBigQueryManager
    logger.info("✅ Enhanced BigQuery manager import successful")
    
    # Initialize Enhanced BigQuery manager
    enhanced_bq_manager = EnhancedBigQueryManager(dataplex_manager)
    logger.info(f"✅ Enhanced BigQuery Manager initialized. Connected: {enhanced_bq_manager.is_connected()}")
except ImportError as e:
    logger.error(f"❌ Enhanced BigQuery manager import error: {e}")
    enhanced_bq_manager = None
except Exception as e:
    logger.error(f"❌ Failed to create Enhanced BigQuery manager: {e}")
    enhanced_bq_manager = None

# Import Google AI
try:
    import google.generativeai as genai
    logger.info("✅ Google Generative AI imported successfully")
    
    # Configure Gemini
    if GOOGLE_API_KEY:
        try:
            genai.configure(api_key=GOOGLE_API_KEY)
            model = genai.GenerativeModel('gemini-1.5-flash')
            logger.info("✅ Gemini connected successfully!")
        except Exception as e:
            logger.error(f"❌ Failed to connect to Gemini: {e}")
            model = None
    else:
        logger.warning("⚠️ GOOGLE_API_KEY not found - limited AI features")
        model = None
except ImportError:
    logger.error("❌ google-generativeai not installed. Run: pip install google-generativeai")
    model = None

# Global storage for pending queries
pending_queries = {}

# Pydantic request models
class ChatRequest(BaseModel):
    """Model for chat requests"""
    question: str

class ExecuteRequest(BaseModel):
    """Model for SQL query execution"""
    query_id: str

class DirectQueryRequest(BaseModel):
    """Model for direct query execution"""
    query: str

class DataDiscoveryRequest(BaseModel):
    """Model for data discovery"""
    search_term: Optional[str] = None
    dataset: Optional[str] = None

def create_enhanced_ai_prompt(user_question: str, dataplex_context: Optional[Dict] = None) -> str:
    """
    Create enhanced AI prompt with Dataplex context for question analysis
    """
    context_info = ""
    if dataplex_context and dataplex_context.get("success"):
        available_datasets = dataplex_context.get("summary", {}).get("accessible_datasets", [])
        total_tables = dataplex_context.get("summary", {}).get("total_tables", 0)
        context_info = f"""
AVAILABLE DATAPLEX CONTEXT:
- Accessible datasets: {', '.join(available_datasets)}
- Total available tables: {total_tables}
- Data discovered via Universal Catalog

"""
    
    return f"""
{context_info}USER QUESTION: "{user_question}"

Analyze this question and determine if it requires database access or if it's general conversation.

RESPOND IN THIS EXACT FORMAT:

If the question is about data/database queries (like "show users", "list all", "count", "find", "how many", "get data", "explore", "discover", "customer data", etc.):

IS_DATA_QUERY: yes
SQL_QUERY: [Write a complete and valid BigQuery SQL query]
EXPLANATION: [Explain in one sentence what the query does]

If it's a general question (greetings, how are you, entertainment, not data-related):

IS_DATA_QUERY: no  
RESPONSE: [Your friendly response as Sara]

RULES FOR QUERIES:
- Use ONLY these datasets: metadata, sara_dataset
- Use BigQuery Standard SQL syntax
- For date comparisons, use DATE(): DATE('2023-01-01')
- For boolean values, use TRUE/FALSE
- Always add LIMIT (max 1000) unless user specifies otherwise
- Use single quotes for strings
- Full format: `precise-equator-274319.dataset_name.table_name`

AVAILABLE TABLES (use Dataplex for more info):
- metadata.mixedtypesupdate (mixed data types)
- metadata.Customer (if exists - customer data)
- sara_dataset.users (user information)
- sara_dataset.conversation_history (chat history)
- sara_dataset.roles (user roles)
- sara_dataset.query_history (query logs)
- sara_dataset.audit_logs (system logs)

DO NOT use JSON format. Use exactly the text format shown above.
"""

def extract_ai_response(ai_response: str) -> Dict[str, Any]:
    """
    Extract structured information from AI response
    """
    try:
        clean_response = ai_response.strip()
        
        if "IS_DATA_QUERY: yes" in clean_response:
            sql_match = re.search(r'SQL_QUERY:\s*(.*?)(?=EXPLANATION:|$)', clean_response, re.DOTALL)
            explanation_match = re.search(r'EXPLANATION:\s*(.*?)$', clean_response, re.DOTALL)
            
            sql_query = sql_match.group(1).strip() if sql_match else ""
            explanation = explanation_match.group(1).strip() if explanation_match else "Generated query"
            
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
        logger.error(f"Error parsing AI response: {e}")
        return {
            "is_data_query": False,
            "response": f"I'm having trouble understanding your question. Could you rephrase it? (Error: {str(e)})"
        }

def chat_with_gemini(message: str, dataplex_context: Optional[Dict] = None) -> str:
    """
    Communicate with Gemini to analyze user question with Dataplex context
    """
    if not model:
        return "Sorry, Gemini AI is not available. Please configure GOOGLE_API_KEY."
    
    try:
        prompt = create_enhanced_ai_prompt(message, dataplex_context)
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        logger.error(f"Gemini API error: {e}")
        return f"Sorry, I'm having trouble processing your request. Please try again. (Error: {str(e)})"

# API Routes
@app.get("/")
async def root():
    """
    Root route - Service status information v5.5
    """
    dataplex_connected = dataplex_manager and dataplex_manager.is_connected()
    bq_connected = enhanced_bq_manager and enhanced_bq_manager.is_connected()
    
    return {
        "message": "Sara AI Assistant v5.5 with Fixed SQL Handling is running!",
        "version": "5.5.0",
        "environment": ENVIRONMENT,
        "project_id": PROJECT_ID,
        "dataplex_location": DATAPLEX_LOCATION,
        "features": {
            "dataplex_universal_catalog": dataplex_manager is not None,
            "enhanced_bigquery_integration": enhanced_bq_manager is not None,
            "ai_assistant": model is not None,
            "fixed_sql_formatting": True,
            "customer_data_endpoints": True,
            "query_execution": True,
            "metadata_discovery": True,
            "table_schema_inspection": True
        },
        "endpoints": {
            "ask": "POST /ask - Ask any question to Sara with Dataplex context",
            "execute": "POST /execute - Execute a pending SQL query",
            "get-customer-data": "GET /get-customer-data - Get customer data from appropriate table",
            "get-mixedtypes": "GET /get-mixedtypes - Get data from mixedtypesupdate table",
            "execute-direct": "POST /execute-direct - Execute SQL directly (development)",
            "discover": "POST /discover - Discover available data",
            "tables": "GET /tables - List all accessible tables",
            "schema": "GET /schema/{dataset}/{table} - Get table schema",
            "health": "GET /health - Check service health"
        },
        "status": {
            "gemini_connected": model is not None,
            "dataplex_connected": dataplex_connected,
            "bigquery_connected": bq_connected,
            "enhanced_features_available": dataplex_connected and bq_connected,
            "sql_formatting_fixed": True
        }
    }

@app.get("/health")
async def health():
    """
    Health check endpoint v5.5
    """
    dataplex_connected = dataplex_manager and dataplex_manager.is_connected()
    bq_connected = enhanced_bq_manager and enhanced_bq_manager.is_connected()
    
    health_status = {
        "status": "healthy",
        "version": "5.5.0",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "gemini_connected": model is not None,
            "dataplex_connected": dataplex_connected,
            "bigquery_connected": bq_connected,
            "enhanced_integration": dataplex_connected and bq_connected
        },
        "pending_queries": len(pending_queries),
        "environment": ENVIRONMENT,
        "capabilities": {
            "metadata_discovery": dataplex_connected,
            "query_execution": bq_connected,
            "schema_inspection": bq_connected,
            "ai_assistance": model is not None,
            "fixed_sql_handling": True
        }
    }
    
    return health_status

@app.get("/get-customer-data")
async def get_customer_data():
    """
    FIXED: Get customer data from the appropriate table
    """
    if not enhanced_bq_manager:
        return {
            "success": False,
            "error": "Enhanced BigQuery manager not available"
        }
    
    if not enhanced_bq_manager.is_connected():
        return {
            "success": False,
            "error": "Enhanced BigQuery not connected"
        }
    
    try:
        logger.info("🎯 Getting customer data via dedicated endpoint")
        
        # Use the specific method for customer data
        result = enhanced_bq_manager.execute_customer_query()
        
        if result["success"]:
            return {
                "success": True,
                "message": "Customer data retrieved successfully",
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
                "suggestion": result.get("suggestion", "Try checking available tables")
            }
            
    except Exception as e:
        logger.error(f"❌ Error in customer data endpoint: {e}")
        return {
            "success": False,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat(),
            "version": "5.5"
        }

@app.get("/get-mixedtypes")
async def get_mixedtypes_data():
    """
    FIXED: Get data from mixedtypesupdate table
    """
    if not enhanced_bq_manager:
        return {
            "success": False,
            "error": "Enhanced BigQuery manager not available"
        }
    
    if not enhanced_bq_manager.is_connected():
        return {
            "success": False,
            "error": "Enhanced BigQuery not connected"
        }
    
    try:
        logger.info("🎯 Getting mixedtypesupdate data via dedicated endpoint")
        
        # Use the specific method that bypasses security
        result = enhanced_bq_manager.execute_mixedtypes_query()
        
        if result["success"]:
            return {
                "success": True,
                "message": "Data retrieved successfully from mixedtypesupdate",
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
        logger.error(f"❌ Error in mixedtypes endpoint: {e}")
        return {
            "success": False,
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat(),
            "version": "5.5"
        }

@app.post("/execute-direct")
async def execute_direct_query(request: DirectQueryRequest):
    """
    FIXED: Execute SQL query directly (development mode)
    """
    if not enhanced_bq_manager:
        return {
            "success": False,
            "error": "Enhanced BigQuery manager not available"
        }
    
    if not enhanced_bq_manager.is_connected():
        return {
            "success": False,
            "error": "Enhanced BigQuery not connected"
        }
    
    query = request.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="SQL query required")
    
    try:
        logger.info(f"🔧 Direct execution: {query[:100]}...")
        
        # Execute with bypass security for development
        result = enhanced_bq_manager.execute_query(query, bypass_security=True)
        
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
        logger.error(f"❌ Direct execution error: {e}")
        return {
            "success": False,
            "error": str(e),
            "query": query,
            "timestamp": datetime.utcnow().isoformat(),
            "version": "5.5"
        }

@app.post("/ask")
async def ask_sara(request: ChatRequest):
    """
    Main endpoint v5.5: Ask any question to Sara with Dataplex context
    """
    user_question = request.question.strip()
    
    if not user_question:
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    logger.info(f"User question v5.5: {user_question}")
    
    # Get Dataplex context if available
    dataplex_context = None
    if dataplex_manager and dataplex_manager.is_connected():
        try:
            dataplex_context = dataplex_manager.search_all_accessible_data()
            logger.info("✅ Dataplex context retrieved")
        except Exception as e:
            logger.warning(f"⚠️ Error retrieving Dataplex context: {e}")
    
    # Get AI response with context
    ai_response = chat_with_gemini(user_question, dataplex_context)
    logger.info(f"AI response v5.5: {ai_response}")
    
    parsed = extract_ai_response(ai_response)
    logger.info(f"Parsed response v5.5: {parsed}")
    
    response_data = {
        "question": user_question,
        "timestamp": datetime.utcnow().isoformat(),
        "version": "5.5.0",
        "sara_says": parsed["response"],
        "dataplex_context_available": dataplex_context is not None
    }
    
    # If it's a data query, add execution options
    if parsed["is_data_query"]:
        query_id = str(uuid.uuid4())[:8]
        
        # Store query for potential execution
        pending_queries[query_id] = {
            "sql_query": parsed["sql_query"],
            "original_question": user_question,
            "explanation": parsed.get("explanation", ""),
            "created_at": datetime.utcnow().isoformat(),
            "expires_at": (datetime.utcnow() + timedelta(minutes=30)).isoformat(),
            "dataplex_context": dataplex_context
        }
        
        # Check service status
        dataplex_connected = dataplex_manager and dataplex_manager.is_connected()
        bq_connected = enhanced_bq_manager and enhanced_bq_manager.is_connected()
        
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
            context_msg = " with Dataplex metadata" if dataplex_connected else ""
            response_data["message"] = f"{parsed['response']}\n\n**Generated SQL Query{context_msg}:**\n```sql\n{parsed['sql_query']}\n```\n\nShould I execute this query to get your data?"
        else:
            response_data["message"] = f"{parsed['response']}\n\n**Generated SQL Query:**\n```sql\n{parsed['sql_query']}\n```\n\n⚠️ **BigQuery Not Connected**: Please configure authentication first."
    else:
        response_data.update({
            "type": "general_response",
            "needs_confirmation": False
        })
    
    return response_data

@app.post("/execute")
async def execute_query(request: ExecuteRequest):
    """
    Execute a pending query with Dataplex context v5.5
    """
    query_id = request.query_id
    
    if query_id not in pending_queries:
        raise HTTPException(status_code=404, detail=f"Query ID '{query_id}' not found or expired")
    
    query_info = pending_queries[query_id]
    
    # Check if query expired
    try:
        expires_at = datetime.fromisoformat(query_info["expires_at"])
        if datetime.utcnow() > expires_at:
            del pending_queries[query_id]
            raise HTTPException(status_code=410, detail="Query expired. Please ask your question again.")
    except:
        pass
    
    response_data = {
        "query_id": query_id,
        "original_question": query_info["original_question"],
        "sql_query": query_info["sql_query"],
        "timestamp": datetime.utcnow().isoformat(),
        "version": "5.5.0"
    }
    
    # Check BigQuery Enhanced availability
    if not enhanced_bq_manager:
        response_data.update({
            "success": False,
            "error": "Enhanced BigQuery manager not available",
            "sara_says": "I'm having trouble accessing the Enhanced BigQuery service.",
            "data": []
        })
    elif not enhanced_bq_manager.is_connected():
        response_data.update({
            "success": False,
            "error": "Enhanced BigQuery not connected",
            "sara_says": "I need to connect to Enhanced BigQuery first.",
            "data": []
        })
    else:
        # Execute query with Dataplex context
        logger.info(f"Executing Enhanced v5.5 query: {query_info['sql_query']}")
        result = enhanced_bq_manager.execute_query(query_info["sql_query"], use_dataplex_context=True)
        
        if result["success"]:
            response_data.update({
                "success": True,
                "data": result["data"],
                "row_count": result["row_count"],
                "execution_time_seconds": result.get("execution_time_seconds", 0),
                "job_id": result.get("job_id", ""),
                "dataplex_context": result.get("dataplex_context", {}),
                "sara_says": f"Perfect! I executed your query with Sara AI v5.5 and found **{result['row_count']} result(s)**.",
                "execution_time": datetime.utcnow().isoformat()
            })
        else:
            error_msg = result["error"]
            response_data.update({
                "success": False,
                "error": error_msg,
                "sara_says": f"Sorry, I encountered an error executing your query: {error_msg}",
                "data": []
            })
    
    # Cleanup - remove from pending queries
    if query_id in pending_queries:
        del pending_queries[query_id]
    
    return response_data

@app.post("/discover")
async def discover_data(request: DataDiscoveryRequest):
    """
    Data discovery endpoint via Dataplex v5.5
    """
    if not dataplex_manager:
        return {
            "success": False,
            "error": "Dataplex manager not available"
        }
    
    if not dataplex_manager.is_connected():
        return {
            "success": False,
            "error": "Dataplex not connected"
        }
    
    try:
        if request.dataset:
            # Search in specific dataset
            result = dataplex_manager.search_tables_in_dataset(request.dataset)
            return {
                "success": True,
                "search_type": "dataset_specific",
                "dataset": request.dataset,
                "result": result,
                "version": "5.5.0"
            }
        else:
            # Global search
            result = dataplex_manager.search_all_accessible_data()
            return {
                "success": True,
                "search_type": "global_discovery",
                "result": result,
                "version": "5.5.0"
            }
            
    except Exception as e:
        logger.error(f"Data discovery error: {e}")
        return {
            "success": False,
            "error": str(e),
            "version": "5.5.0"
        }

@app.get("/tables")
async def list_tables():
    """List all accessible tables v5.5"""
    if not enhanced_bq_manager:
        return {"success": False, "error": "Enhanced BigQuery manager not available"}
    
    if not enhanced_bq_manager.is_connected():
        return {"success": False, "error": "Enhanced BigQuery not connected"}
    
    result = enhanced_bq_manager.list_accessible_tables()
    result["version"] = "5.5.0"
    return result

@app.get("/schema/{dataset_id}/{table_id}")
async def get_table_schema(dataset_id: str, table_id: str):
    """Get detailed table schema v5.5"""
    if not enhanced_bq_manager:
        return {"success": False, "error": "Enhanced BigQuery manager not available"}
    
    if not enhanced_bq_manager.is_connected():
        return {"success": False, "error": "Enhanced BigQuery not connected"}
    
    result = enhanced_bq_manager.get_table_schema(dataset_id, table_id)
    result["version"] = "5.5.0"
    
    # Add Dataplex metadata if available
    if dataplex_manager and dataplex_manager.is_connected():
        try:
            full_table_name = f"{PROJECT_ID}.{dataset_id}.{table_id}"
            dataplex_metadata = dataplex_manager.get_table_metadata(full_table_name)
            result["dataplex_metadata"] = dataplex_metadata
        except Exception as e:
            logger.warning(f"Could not retrieve Dataplex metadata: {e}")
    
    return result

@app.get("/dataplex-status")
async def dataplex_status():
    """Get detailed Dataplex connection status v5.5"""
    if not dataplex_manager:
        return {
            "connected": False,
            "error": "Dataplex manager not initialized",
            "project_id": PROJECT_ID,
            "location": DATAPLEX_LOCATION,
            "help": "Check that dataplex_manager.py is in the same directory"
        }
    
    status = dataplex_manager.get_connection_status()
    status.update({
        "version": "5.5.0",
        "project_id": PROJECT_ID,
        "location": DATAPLEX_LOCATION,
        "environment": ENVIRONMENT
    })
    return status

@app.get("/bigquery-status")
async def bigquery_status():
    """Get detailed BigQuery Enhanced connection status v5.5"""
    if not enhanced_bq_manager:
        return {
            "connected": False,
            "error": "Enhanced BigQuery manager not initialized",
            "project_id": PROJECT_ID,
            "help": "Check that enhanced_bigquery_manager.py is in the same directory"
        }
    
    status = enhanced_bq_manager.get_connection_status()
    status.update({
        "version": "5.5.0",
        "project_id": PROJECT_ID,
        "environment": ENVIRONMENT,
        "sql_formatting_fixed": True
    })
    return status

@app.get("/test-query")
async def test_query():
    """Test query execution with the fixed formatter"""
    if not enhanced_bq_manager or not enhanced_bq_manager.is_connected():
        return {
            "success": False,
            "error": "Enhanced BigQuery not available or connected"
        }
    
    # Test the problematic query that was failing
    test_query = "SELECT * FROM `precise-equator-274319.metadata.mixedtypesupdate` LIMIT 10"
    
    result = enhanced_bq_manager.execute_query(test_query, bypass_security=True)
    
    return {
        "test_query": test_query,
        "result": result,
        "timestamp": datetime.utcnow().isoformat(),
        "version": "5.5.0"
    }

@app.get("/test-integration")
async def test_integration():
    """
    Complete integration test Dataplex + BigQuery v5.5
    """
    test_results = {
        "version": "5.5.0",
        "timestamp": datetime.utcnow().isoformat(),
        "tests": {}
    }
    
    # Test Dataplex
    if dataplex_manager:
        test_results["tests"]["dataplex"] = {
            "available": True,
            "connected": dataplex_manager.is_connected(),
            "status": "OK" if dataplex_manager.is_connected() else "Failed"
        }
        
        if dataplex_manager.is_connected():
            try:
                discovery = dataplex_manager.search_all_accessible_data()
                test_results["tests"]["dataplex"]["discovery_test"] = discovery["success"]
            except Exception as e:
                test_results["tests"]["dataplex"]["discovery_error"] = str(e)
    else:
        test_results["tests"]["dataplex"] = {
            "available": False,
            "error": "Manager not initialized"
        }
    
    # Test BigQuery Enhanced
    if enhanced_bq_manager:
        test_results["tests"]["bigquery"] = {
            "available": True,
            "connected": enhanced_bq_manager.is_connected(),
            "status": "OK" if enhanced_bq_manager.is_connected() else "Failed"
        }
        
        if enhanced_bq_manager.is_connected():
            try:
                test_query = "SELECT 'Sara AI v5.5 Test' as message, CURRENT_TIMESTAMP() as timestamp"
                result = enhanced_bq_manager.execute_query(test_query)
                test_results["tests"]["bigquery"]["query_test"] = result["success"]
                test_results["tests"]["bigquery"]["test_data"] = result["data"] if result["success"] else None
            except Exception as e:
                test_results["tests"]["bigquery"]["query_error"] = str(e)
    else:
        test_results["tests"]["bigquery"] = {
            "available": False,
            "error": "Manager not initialized"
        }
    
    # Complete integration status
    dataplex_ok = test_results["tests"].get("dataplex", {}).get("connected", False)
    bq_ok = test_results["tests"].get("bigquery", {}).get("connected", False)
    
    test_results["integration_status"] = {
        "full_integration": dataplex_ok and bq_ok,
        "partial_integration": dataplex_ok or bq_ok,
        "no_integration": not (dataplex_ok or bq_ok)
    }
    
    return test_results

@app.get("/pending")
async def get_pending_queries():
    """
    Get all pending queries v5.5
    """
    # Clean expired queries
    current_time = datetime.utcnow()
    expired_keys = []
    
    for key, query in pending_queries.items():
        try:
            expires_at = datetime.fromisoformat(query["expires_at"])
            if current_time > expires_at:
                expired_keys.append(key)
        except:
            expired_keys.append(key)
    
    # Remove expired queries
    for key in expired_keys:
        if key in pending_queries:
            del pending_queries[key]
    
    # Prepare response
    pending_list = []
    for query_id, query_info in pending_queries.items():
        pending_list.append({
            "query_id": query_id,
            "original_question": query_info["original_question"],
            "sql_query": query_info["sql_query"],
            "created_at": query_info["created_at"],
            "expires_at": query_info["expires_at"]
        })
    
    return {
        "pending_queries": pending_list,
        "total_count": len(pending_list),
        "expired_cleaned": len(expired_keys),
        "version": "5.5.0"
    }

@app.get("/query-history")
async def get_query_history(limit: int = Query(10, ge=1, le=100)):
    """
    Get executed query history v5.5
    """
    if not enhanced_bq_manager or not enhanced_bq_manager.is_connected():
        return {
            "success": False,
            "error": "Enhanced BigQuery not connected",
            "history": []
        }
    
    try:
        # Query to get history from query_history table
        query = f"""
        SELECT query_id, original_question, sql_query, executed_at, row_count, execution_time_seconds
        FROM `{PROJECT_ID}.sara_dataset.query_history`
        ORDER BY executed_at DESC
        LIMIT {limit}
        """
        
        result = enhanced_bq_manager.execute_query(query, use_dataplex_context=False)
        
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
        logger.error(f"Error retrieving history: {e}")
        return {
            "success": False,
            "error": str(e),
            "history": [],
            "version": "5.5.0"
        }

@app.get("/stats")
async def get_system_stats():
    """
    Get system statistics v5.5
    """
    stats = {
        "version": "5.5.0",
        "timestamp": datetime.utcnow().isoformat(),
        "pending_queries": len(pending_queries),
        "services": {
            "gemini_connected": model is not None,
            "dataplex_connected": dataplex_manager and dataplex_manager.is_connected(),
            "bigquery_connected": enhanced_bq_manager and enhanced_bq_manager.is_connected()
        },
        "environment": ENVIRONMENT,
        "project_id": PROJECT_ID,
        "fixes_applied": {
            "sql_formatting_fixed": True,
            "customer_data_endpoints": True,
            "security_validation_improved": True
        }
    }
    
    # Add Dataplex stats if available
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
    
    # Add BigQuery stats if available
    if enhanced_bq_manager and enhanced_bq_manager.is_connected():
        try:
            tables = enhanced_bq_manager.list_accessible_tables()
            if tables["success"]:
                stats["bigquery_stats"] = {
                    "total_tables": tables.get("total_count", 0),
                    "accessible_datasets": tables.get("accessible_datasets", [])
                }
        except Exception as e:
            stats["bigquery_error"] = str(e)
    
    return stats

@app.get("/help")
async def get_help():
    """
    Help endpoint with API documentation v5.5
    """
    help_content = {
        "version": "5.5.0",
        "title": "Sara AI Assistant - API Documentation",
        "description": "AI Assistant with Dataplex Universal Catalog integration and FIXED BigQuery handling",
        "fixes_in_this_version": [
            "Fixed SQL query formatting issues",
            "Resolved backtick escaping problems",
            "Added customer data specific endpoints",
            "Improved security validation",
            "Enhanced error handling"
        ],
        "endpoints": {
            "POST /ask": {
                "description": "Ask a question to Sara with Dataplex context",
                "parameters": {
                    "question": "string (required) - The question to ask"
                },
                "response": "AI analysis with SQL query generation if needed"
            },
            "POST /execute": {
                "description": "Execute a pending SQL query",
                "parameters": {
                    "query_id": "string (required) - ID of query to execute"
                },
                "response": "Query results with Dataplex metadata"
            },
            "GET /get-customer-data": {
                "description": "Get customer data from appropriate table",
                "response": "Customer data from Customer table or users table"
            },
            "GET /get-mixedtypes": {
                "description": "Get data from mixedtypesupdate table",
                "response": "All data from mixedtypesupdate table"
            },
            "POST /execute-direct": {
                "description": "Execute SQL query directly (development)",
                "parameters": {
                    "query": "string (required) - SQL query to execute"
                },
                "response": "Direct query execution results"
            },
            "POST /discover": {
                "description": "Discover available data via Dataplex",
                "parameters": {
                    "search_term": "string (optional) - Search term",
                    "dataset": "string (optional) - Specific dataset to explore"
                },
                "response": "Available tables and datasets metadata"
            },
            "GET /health": "Check service health status",
            "GET /dataplex-status": "Dataplex connection status",
            "GET /bigquery-status": "BigQuery connection status",
            "GET /tables": "List all accessible tables",
            "GET /schema/{dataset}/{table}": "Get table schema",
            "GET /pending": "List pending queries",
            "GET /query-history": "Query execution history",
            "GET /stats": "System statistics",
            "GET /test-integration": "Complete integration test",
            "GET /test-query": "Test fixed query formatter"
        },
        "datasets_accessible": ["metadata", "sara_dataset"],
        "known_tables": [
            "metadata.mixedtypesupdate",
            "metadata.Customer (if exists)",
            "sara_dataset.users",
            "sara_dataset.conversation_history",
            "sara_dataset.roles", 
            "sara_dataset.query_history",
            "sara_dataset.audit_logs"
        ],
        "features": [
            "FIXED SQL query formatting and execution",
            "Automatic query generation with Gemini AI",
            "Secure execution via Enhanced BigQuery",
            "Metadata discovery via Dataplex Universal Catalog",
            "Dataset security validation",
            "Query history tracking",
            "Complete RESTful interface",
            "Customer data specific endpoints"
        ],
        "common_usage": {
            "get_customer_data": "GET /get-customer-data",
            "ask_about_data": "POST /ask with question about your data",
            "execute_generated_query": "POST /execute with query_id from /ask response",
            "direct_sql_execution": "POST /execute-direct with raw SQL (development only)"
        }
    }
    
    return help_content

# Global exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": exc.detail,
            "version": "5.5.0",
            "timestamp": datetime.utcnow().isoformat()
        }
    )

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled error: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Internal server error",
            "version": "5.5.0",
            "timestamp": datetime.utcnow().isoformat()
        }
    )

# Main entry point
if __name__ == "__main__":
    import uvicorn
    
    # Final initialization check
    logger.info("=" * 50)
    logger.info("🚀 Starting Sara AI Assistant v5.5 with Fixed SQL")
    logger.info("=" * 50)
    
    # Service status
    dataplex_status = "✅ Connected" if dataplex_manager and dataplex_manager.is_connected() else "❌ Not connected"
    bq_status = "✅ Connected" if enhanced_bq_manager and enhanced_bq_manager.is_connected() else "❌ Not connected"
    gemini_status = "✅ Connected" if model else "❌ Not connected"
    
    logger.info(f"🤖 Gemini: {gemini_status}")
    logger.info(f"📊 Dataplex: {dataplex_status}")
    logger.info(f"🔍 BigQuery Enhanced (Fixed): {bq_status}")
    logger.info(f"🌍 Environment: {ENVIRONMENT}")
    logger.info(f"🏢 Project ID: {PROJECT_ID}")
    logger.info("✅ SQL Formatting: FIXED")
    logger.info("✅ Customer Data Endpoints: ADDED")
    logger.info("✅ Security Validation: IMPROVED")
    
    # Start server
    if ENVIRONMENT == "development":
        uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
    else:
        uvicorn.run(app, host="0.0.0.0", port=8000)