"""
Enhanced BigQuery Manager with Multi-Region Dataset Support
Version 5.6 - Fixed dataset location issues and improved discovery
"""

import os
import json
from google.cloud import bigquery
from google.oauth2 import service_account
from google.auth import default
from typing import Dict, Any, Optional, List
import logging
from datetime import datetime
import re

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EnhancedBigQueryManager:
    """
    Enhanced BigQuery manager with multi-region dataset support
    """
    
    def __init__(self, dataplex_manager=None):
        """
        Initialize BigQuery manager with multi-region support
        """
        self.project_id = os.getenv("PROJECT_ID", "precise-equator-274319")
        self.default_location = os.getenv("BIGQUERY_LOCATION", "US")
        self.client = None
        self.connection_tested = False
        self.dataplex_manager = dataplex_manager
        
        # Dataset-specific locations (discovered dynamically)
        self.dataset_locations = {}
        self.discovered_datasets = []
        
        # Authorized datasets for direct access
        self.accessible_datasets = ["metadata", "sara_dataset"]
        
        logger.info(f"🔧 Initializing BigQuery Enhanced v5.6 for project: {self.project_id}")
        
        self._initialize_client()
        if self.client:
            self._discover_datasets()
    
    def _initialize_client(self):
        """
        Initialize BigQuery client with improved credential handling
        """
        try:
            # First attempt: explicit service account file
            service_account_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
            if service_account_path and os.path.exists(service_account_path):
                logger.info(f"🔐 Authenticating with file: {service_account_path}")
                credentials = service_account.Credentials.from_service_account_file(
                    service_account_path,
                    scopes=['https://www.googleapis.com/auth/cloud-platform']
                )
                self.client = bigquery.Client(
                    credentials=credentials,
                    project=self.project_id
                )
                logger.info("✅ BigQuery client initialized with service account file")
                return
            
            # Second attempt: local service account files
            local_service_account_paths = [
                "./precise-equator-274319-febbdaa2f15a.json",
                "precise-equator-274319-febbdaa2f15a.json",
                f"./{self.project_id}-febbdaa2f15a.json"
            ]
            
            for local_path in local_service_account_paths:
                if os.path.exists(local_path):
                    logger.info(f"🔐 Authenticating with local file: {local_path}")
                    credentials = service_account.Credentials.from_service_account_file(
                        local_path,
                        scopes=['https://www.googleapis.com/auth/cloud-platform']
                    )
                    self.client = bigquery.Client(
                        credentials=credentials,
                        project=self.project_id
                    )
                    logger.info("✅ BigQuery client initialized with local service account")
                    return
                
            # Third attempt: Application Default Credentials
            logger.info("🔐 Attempting with Application Default Credentials...")
            credentials, _ = default(scopes=['https://www.googleapis.com/auth/cloud-platform'])
            self.client = bigquery.Client(
                credentials=credentials,
                project=self.project_id
            )
            logger.info("✅ BigQuery client initialized with ADC")
            
        except Exception as e:
            logger.error(f"❌ BigQuery initialization error: {e}")
            self.client = None
    
    def _discover_datasets(self):
        """
        Discover all datasets and their locations in the project
        """
        if not self.client:
            return
            
        try:
            logger.info("🔍 Discovering datasets and their locations...")
            datasets = list(self.client.list_datasets())
            
            for dataset in datasets:
                dataset_id = dataset.dataset_id
                self.discovered_datasets.append(dataset_id)
                
                try:
                    # Get detailed dataset info including location
                    dataset_ref = self.client.get_dataset(f"{self.project_id}.{dataset_id}")
                    location = dataset_ref.location
                    self.dataset_locations[dataset_id] = location
                    logger.info(f"📊 Found dataset: {dataset_id} (location: {location})")
                except Exception as e:
                    logger.warning(f"⚠️ Could not get location for dataset {dataset_id}: {e}")
                    # Use default location as fallback
                    self.dataset_locations[dataset_id] = self.default_location
            
            logger.info(f"✅ Discovered {len(self.discovered_datasets)} datasets")
            logger.info(f"📍 Dataset locations: {self.dataset_locations}")
            
        except Exception as e:
            logger.error(f"❌ Error discovering datasets: {e}")
    
    def _get_dataset_location(self, dataset_id: str) -> str:
        """
        Get the correct location for a dataset
        """
        if dataset_id in self.dataset_locations:
            return self.dataset_locations[dataset_id]
        
        # Try to discover the dataset location on-demand
        try:
            dataset_ref = self.client.get_dataset(f"{self.project_id}.{dataset_id}")
            location = dataset_ref.location
            self.dataset_locations[dataset_id] = location
            logger.info(f"🔍 Discovered location for {dataset_id}: {location}")
            return location
        except Exception as e:
            logger.warning(f"⚠️ Could not determine location for {dataset_id}, using default: {self.default_location}")
            return self.default_location
    
    def _test_connection(self):
        """
        Test BigQuery connection with dataset validation
        """
        if not self.client:
            return False
            
        try:
            # Basic test
            query = "SELECT 1 as test_connection, CURRENT_TIMESTAMP() as timestamp"
            query_job = self.client.query(query)
            results = list(query_job.result())
            
            if results:
                logger.info("✅ BigQuery Enhanced connectivity test successful")
                self.connection_tested = True
                return True
                
        except Exception as e:
            logger.error(f"❌ BigQuery Enhanced connection test failed: {e}")
        
        return False
    
    def is_connected(self) -> bool:
        """
        Check if BigQuery is connected
        """
        if not self.client:
            return False
            
        if self.connection_tested:
            return True
            
        return self._test_connection()
    
    def _fix_query_format(self, query: str) -> str:
        """
        FIXED: Properly format queries for BigQuery - corrected version
        """
        if not query or not isinstance(query, str):
            return query
            
        # Clean the query
        query = query.strip()
        
        # Remove any problematic escape characters or double backticks
        query = re.sub(r'\\`', '`', query)  # Fix escaped backticks
        query = re.sub(r'`{2,}', '`', query)  # Fix double backticks
        
        # Fix table references - ensure proper backtick formatting
        # Pattern: FROM table_name -> FROM `project.dataset.table`
        patterns_to_fix = [
            # Fix bare table names with dataset prefix
            (r'\bFROM\s+([a-zA-Z0-9_-]+)\.([a-zA-Z0-9_-]+)\b', fr'FROM `{self.project_id}.\1.\2`'),
            (r'\bJOIN\s+([a-zA-Z0-9_-]+)\.([a-zA-Z0-9_-]+)\b', fr'JOIN `{self.project_id}.\1.\2`'),
            
            # Fix project.dataset.table format without backticks
            (r'\bFROM\s+([a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+)\b(?!`)', r'FROM `\1`'),
            (r'\bJOIN\s+([a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+\.[a-zA-Z0-9_-]+)\b(?!`)', r'JOIN `\1`'),
        ]
        
        for pattern, replacement in patterns_to_fix:
            query = re.sub(pattern, replacement, query, flags=re.IGNORECASE)
        
        # Normalize whitespace
        query = re.sub(r'\s+', ' ', query).strip()
        
        return query
    
    def execute_query(self, query: str, use_dataplex_context: bool = True, bypass_security: bool = False) -> Dict[str, Any]:
        """
        Execute SQL query with multi-region support
        """
        if not self.client:
            return {
                "success": False,
                "error": "BigQuery not connected",
                "data": [],
                "row_count": 0
            }
        
        try:
            query = query.strip()
            if not query:
                return {
                    "success": False,
                    "error": "Empty query",
                    "data": [],
                    "row_count": 0
                }
            
            # Fix query formatting
            original_query = query
            query = self._fix_query_format(query)
            
            logger.info(f"🔍 Original query: {original_query}")
            logger.info(f"🔍 Formatted query: {query}")
            
            # Security validation
            if not bypass_security:
                security_result = self._validate_query_security_fixed(query)
                if not security_result["valid"]:
                    return {
                        "success": False,
                        "error": security_result["error"],
                        "data": [],
                        "row_count": 0
                    }
                else:
                    logger.info(f"✅ {security_result['message']}")
            
            # Add LIMIT if not present (for SELECT queries only)
            if ("LIMIT" not in query.upper() and 
                query.upper().startswith("SELECT") and 
                not query.upper().startswith("SELECT COUNT")):
                query += " LIMIT 1000"
            
            # Determine the appropriate job location based on datasets used
            job_location = self._determine_job_location(query)
            logger.info(f"🌍 Using job location: {job_location}")
            
            logger.info(f"🔍 Executing Enhanced v5.6 query: {query}")
            
            start_time = datetime.now()
            
            # Create job config with the correct location
            job_config = bigquery.QueryJobConfig()
            job_config.use_query_cache = True
            job_config.use_legacy_sql = False
            
            query_job = self.client.query(query, job_config=job_config, location=job_location)
            results = query_job.result(timeout=60)
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Convert to list of dictionaries
            data = []
            for row in results:
                row_dict = {}
                for key, value in row.items():
                    if hasattr(value, 'isoformat'):
                        row_dict[key] = value.isoformat()
                    elif value is None:
                        row_dict[key] = None
                    else:
                        row_dict[key] = value
                data.append(row_dict)
            
            logger.info(f"✅ Enhanced v5.6 query executed: {len(data)} rows in {execution_time:.2f}s")
            
            result = {
                "success": True,
                "data": data,
                "row_count": len(data),
                "query": query,
                "original_query": original_query,
                "execution_time_seconds": execution_time,
                "job_id": query_job.job_id,
                "job_location": job_location,
                "version": "5.6"
            }
            
            # Add Dataplex context if available
            if use_dataplex_context and self.dataplex_manager:
                result["dataplex_context"] = self._get_query_context(query)
            
            return result
        
        except Exception as e:
            error_message = str(e)
            logger.error(f"❌ Enhanced v5.6 query execution failed: {error_message}")
            
            return {
                "success": False,
                "error": error_message,
                "data": [],
                "row_count": 0,
                "query": query,
                "original_query": original_query if 'original_query' in locals() else query,
                "version": "5.6"
            }
    
    def _determine_job_location(self, query: str) -> str:
        """
        Determine the appropriate job location based on datasets referenced in the query
        """
        # Extract dataset names from the query
        dataset_names = self._extract_dataset_names(query)
        
        if not dataset_names:
            return self.default_location
        
        # Get locations for all referenced datasets
        locations = []
        for dataset_name in dataset_names:
            location = self._get_dataset_location(dataset_name)
            if location not in locations:
                locations.append(location)
        
        # If all datasets are in the same location, use that location
        if len(locations) == 1:
            return locations[0]
        
        # If datasets are in different locations, prioritize known locations
        priority_locations = ["us-east1", "us-central1", "US", "EU"]
        for loc in priority_locations:
            if loc in locations:
                logger.info(f"🎯 Multiple locations found {locations}, using priority location: {loc}")
                return loc
        
        # Fallback to first location found
        if locations:
            logger.info(f"🎯 Using first location found: {locations[0]}")
            return locations[0]
        
        return self.default_location
    
    def _extract_dataset_names(self, query: str) -> List[str]:
        """
        Extract dataset names from SQL query
        """
        dataset_names = []
        
        # Patterns to capture dataset references
        patterns = [
            # project.dataset.table format
            r'FROM\s+`?[^.`\s]+\.([^.`\s]+)\.[^.`\s]+`?',
            r'JOIN\s+`?[^.`\s]+\.([^.`\s]+)\.[^.`\s]+`?',
            # dataset.table format  
            r'FROM\s+`?([^.`\s]+)\.[^.`\s]+`?(?:\s|$|,|\)|;)',
            r'JOIN\s+`?([^.`\s]+)\.[^.`\s]+`?(?:\s|$|,|\)|;)',
        ]
        
        query_upper = query.upper()
        for pattern in patterns:
            matches = re.findall(pattern, query_upper, re.IGNORECASE)
            for match in matches:
                dataset_name = match.lower().strip('`').strip()
                if (dataset_name and 
                    dataset_name not in ['select', 'from', 'where', 'and', 'or'] and 
                    dataset_name not in dataset_names):
                    dataset_names.append(dataset_name)
        
        logger.info(f"🔍 Extracted datasets from query: {dataset_names}")
        return dataset_names
    
    def _validate_query_security_fixed(self, query: str) -> Dict[str, Any]:
        """
        FIXED: Enhanced and more permissive security validation
        """
        query_upper = query.upper()
        
        # Basic security checks (malicious patterns)
        dangerous_patterns = [
            r'\bDROP\b',
            r'\bDELETE\b.*\bFROM\b',
            r'\bTRUNCATE\b',
            r'\bINSERT\b.*\bINTO\b',
            r'\bUPDATE\b.*\bSET\b',
            r'\bCREATE\b',
            r'\bALTER\b',
            r';\s*DROP',  # SQL injection
            r'--',       # SQL comments
            r'/\*.*\*/'  # Block comments
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, query_upper, re.IGNORECASE):
                return {
                    "valid": False,
                    "error": f"Dangerous pattern detected: {pattern}",
                    "message": "Query blocked for security"
                }
        
        # Dataset validation - more flexible version
        dataset_validation = self._check_dataset_access_fixed(query_upper)
        if not dataset_validation["valid"]:
            return dataset_validation
        
        return {
            "valid": True,
            "message": "Query successfully validated",
            "datasets_found": dataset_validation.get("datasets_found", [])
        }
    
    def _check_dataset_access_fixed(self, query_upper: str) -> Dict[str, Any]:
        """
        FIXED: Flexible dataset access verification
        """
        # Extract dataset names
        dataset_names = self._extract_dataset_names(query_upper.lower())
        
        # If no dataset found, allow (simple queries like SELECT 1)
        if not dataset_names:
            return {
                "valid": True,
                "message": "No specific dataset found - query allowed",
                "datasets_found": []
            }
        
        # Check if found datasets are authorized or discovered
        allowed_datasets = set(self.accessible_datasets)
        # Add all discovered datasets to allowed (more permissive)
        allowed_datasets.update(self.discovered_datasets)
        
        unauthorized = set()
        
        for dataset in dataset_names:
            if not any(dataset.lower() == allowed.lower() for allowed in allowed_datasets):
                unauthorized.add(dataset)
        
        if unauthorized:
            return {
                "valid": False,
                "error": f"Unauthorized access to datasets: {', '.join(unauthorized)}. Available: {', '.join(sorted(allowed_datasets))}",
                "message": "Unauthorized datasets detected"
            }
        
        return {
            "valid": True,
            "message": f"Authorized datasets: {', '.join(dataset_names)}",
            "datasets_found": dataset_names
        }
    
    def execute_customer_query(self) -> Dict[str, Any]:
        """
        Specific method to execute query on Customer table if it exists
        """
        # First, check if Customer table exists in metadata dataset
        try:
            tables_result = self.list_tables_in_dataset("metadata")
            if tables_result["success"]:
                table_names = [table["table_id"].lower() for table in tables_result["tables"]]
                if "customer" in table_names:
                    query = f"SELECT * FROM `{self.project_id}.metadata.Customer` LIMIT 1000"
                    logger.info("🎯 Executing specific query for Customer table")
                    return self.execute_query(query, use_dataplex_context=True, bypass_security=True)
                else:
                    return {
                        "success": False,
                        "error": "Customer table not found in metadata dataset",
                        "available_tables": table_names,
                        "suggestion": "Use mixedtypesupdate or check sara_dataset.users for customer data"
                    }
        except Exception as e:
            logger.error(f"Error checking for Customer table: {e}")
        
        # Fallback to users table in sara_dataset
        query = f"SELECT * FROM `{self.project_id}.sara_dataset.users` LIMIT 1000"
        logger.info("🎯 Falling back to users table for customer data")
        return self.execute_query(query, use_dataplex_context=True, bypass_security=True)
    
    def execute_mixedtypes_query(self) -> Dict[str, Any]:
        """
        Specific method to execute query on mixedtypesupdate table
        """
        query = f"SELECT * FROM `{self.project_id}.metadata.mixedtypesupdate` LIMIT 1000"
        logger.info("🎯 Executing specific query for mixedtypesupdate")
        
        # Bypass security for this specific query
        return self.execute_query(query, use_dataplex_context=True, bypass_security=True)
    
    def list_tables_in_dataset(self, dataset_id: str) -> Dict[str, Any]:
        """
        List all tables in a specific dataset with correct location
        """
        if not self.client:
            return {"success": False, "error": "Not connected"}
        
        try:
            dataset_location = self._get_dataset_location(dataset_id)
            dataset_ref = f"{self.project_id}.{dataset_id}"
            dataset = self.client.get_dataset(dataset_ref)
            tables = list(self.client.list_tables(dataset))
            
            table_list = []
            for table in tables:
                table_info = {
                    "table_id": table.table_id,
                    "dataset_id": dataset_id,
                    "full_table_id": f"{table.project}.{table.dataset_id}.{table.table_id}",
                    "table_type": table.table_type,
                    "created": table.created.isoformat() if table.created else None,
                    "modified": table.modified.isoformat() if table.modified else None,
                    "num_rows": table.num_rows,
                    "num_bytes": table.num_bytes,
                    "location": dataset_location
                }
                table_list.append(table_info)
            
            return {
                "success": True,
                "dataset_id": dataset_id,
                "dataset_location": dataset_location,
                "tables": table_list,
                "table_count": len(table_list),
                "version": "5.6"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "dataset_id": dataset_id,
                "version": "5.6"
            }
    
    def list_accessible_tables(self) -> Dict[str, Any]:
        """
        List all accessible tables in all discovered datasets
        """
        if not self.client:
            return {
                "success": False, 
                "error": "Not connected",
                "tables": []
            }
        
        try:
            all_tables = []
            dataset_summary = {}
            
            # Use discovered datasets instead of hardcoded list
            for dataset_id in self.discovered_datasets:
                try:
                    dataset_location = self.dataset_locations.get(dataset_id, self.default_location)
                    dataset_ref = f"{self.project_id}.{dataset_id}"
                    dataset = self.client.get_dataset(dataset_ref)
                    tables = list(self.client.list_tables(dataset))
                    
                    dataset_tables = []
                    for table in tables:
                        table_info = {
                            "table_id": table.table_id,
                            "dataset_id": dataset_id,
                            "full_table_id": f"{table.project}.{table.dataset_id}.{table.table_id}",
                            "table_type": table.table_type,
                            "created": table.created.isoformat() if table.created else None,
                            "modified": table.modified.isoformat() if table.modified else None,
                            "num_rows": table.num_rows,
                            "num_bytes": table.num_bytes,
                            "location": dataset_location
                        }
                        dataset_tables.append(table_info)
                        all_tables.append(table_info)
                    
                    dataset_summary[dataset_id] = {
                        "table_count": len(dataset_tables),
                        "tables": dataset_tables,
                        "location": dataset_location
                    }
                    
                    logger.info(f"📋 Dataset {dataset_id}: {len(dataset_tables)} tables (location: {dataset_location})")
                    
                except Exception as e:
                    logger.warning(f"⚠️ Error accessing dataset {dataset_id}: {e}")
                    dataset_summary[dataset_id] = {
                        "error": str(e),
                        "table_count": 0,
                        "tables": []
                    }
            
            return {
                "success": True,
                "tables": all_tables,
                "total_count": len(all_tables),
                "datasets": dataset_summary,
                "accessible_datasets": self.discovered_datasets,
                "dataset_locations": self.dataset_locations,
                "version": "5.6"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "tables": [],
                "version": "5.6"
            }
    
    def get_table_schema(self, dataset_id: str, table_id: str) -> Dict[str, Any]:
        """
        Get detailed schema of a table with location info
        """
        if not self.client:
            return {"success": False, "error": "BigQuery not connected"}
        
        try:
            table_ref = f"{self.project_id}.{dataset_id}.{table_id}"
            table = self.client.get_table(table_ref)
            dataset_location = self.dataset_locations.get(dataset_id, self.default_location)
            
            # Extract schema
            schema_fields = []
            for field in table.schema:
                field_info = {
                    "name": field.name,
                    "field_type": field.field_type,
                    "mode": field.mode,
                    "description": field.description or ""
                }
                schema_fields.append(field_info)
            
            table_info = {
                "table_id": table.table_id,
                "dataset_id": table.dataset_id,
                "project_id": table.project,
                "location": dataset_location,
                "created": table.created.isoformat() if table.created else None,
                "modified": table.modified.isoformat() if table.modified else None,
                "num_rows": table.num_rows,
                "num_bytes": table.num_bytes,
                "schema": schema_fields,
                "description": table.description or ""
            }
            
            return {
                "success": True,
                "table_info": table_info,
                "schema_fields": len(schema_fields),
                "version": "5.6"
            }
            
        except Exception as e:
            logger.error(f"❌ Error retrieving schema: {e}")
            return {
                "success": False,
                "error": str(e),
                "version": "5.6"
            }
    
    def _get_query_context(self, query: str) -> Dict[str, Any]:
        """
        Get Dataplex context for a query
        """
        if not self.dataplex_manager or not self.dataplex_manager.is_connected():
            return {"available": False, "reason": "Dataplex not connected"}
        
        try:
            # Extract tables referenced in the query
            referenced_tables = self._extract_table_references(query)
            
            context = {
                "available": True,
                "referenced_tables": referenced_tables,
                "metadata_summary": {}
            }
            
            # Get metadata for each referenced table
            for table_ref in referenced_tables:
                try:
                    if hasattr(self.dataplex_manager, 'get_table_metadata'):
                        metadata = self.dataplex_manager.get_table_metadata(table_ref)
                        if metadata.get("success"):
                            context["metadata_summary"][table_ref] = metadata["metadata"]
                except Exception as e:
                    logger.warning(f"Error retrieving metadata for {table_ref}: {e}")
            
            return context
            
        except Exception as e:
            return {"available": False, "error": str(e)}
    
    def _extract_table_references(self, query: str) -> List[str]:
        """
        Extract table references from SQL query
        """
        table_refs = []
        
        # Patterns to capture table references
        patterns = [
            r'FROM\s+`?([^.`\s]+\.[^.`\s]+\.[^.`\s]+)`?',  # project.dataset.table
            r'FROM\s+`?([^.`\s]+\.[^.`\s]+)`?',            # dataset.table
            r'JOIN\s+`?([^.`\s]+\.[^.`\s]+\.[^.`\s]+)`?',  # JOIN project.dataset.table
            r'JOIN\s+`?([^.`\s]+\.[^.`\s]+)`?',            # JOIN dataset.table
        ]
        
        query_upper = query.upper()
        for pattern in patterns:
            matches = re.findall(pattern, query_upper)
            table_refs.extend(matches)
        
        # Remove duplicates and normalize
        unique_refs = []
        for ref in table_refs:
            if ref not in unique_refs:
                unique_refs.append(ref)
        
        return unique_refs
    
    def get_connection_status(self) -> Dict[str, Any]:
        """
        Return Enhanced v5.6 connection status with multi-region info
        """
        return {
            "connected": self.is_connected(),
            "project_id": self.project_id,
            "default_location": self.default_location,
            "dataset_locations": self.dataset_locations,
            "discovered_datasets": self.discovered_datasets,
            "accessible_datasets": self.accessible_datasets,
            "credentials_configured": self.client is not None,
            "dataplex_integration": self.dataplex_manager is not None and hasattr(self.dataplex_manager, 'is_connected') and self.dataplex_manager.is_connected(),
            "enhanced_features": True,
            "multi_region_support": True,
            "version": "5.6",
            "security_mode": "enhanced_fixed"
        }
    
    def test_connection_with_query(self, query: str = "SELECT 1 as test") -> Dict[str, Any]:
        """
        Test connection with a specific query
        """
        if not self.client:
            return {
                "success": False,
                "error": "BigQuery client not initialized",
                "connected": False
            }
        
        try:
            result = self.execute_query(query, bypass_security=True)
            return {
                "success": result["success"],
                "connected": result["success"],
                "error": result.get("error"),
                "data": result.get("data", []),
                "execution_time": result.get("execution_time_seconds", 0),
                "job_location": result.get("job_location")
            }
        except Exception as e:
            return {
                "success": False,
                "connected": False,
                "error": str(e)
            }

# Global instance (will be initialized in main.py with dataplex_manager)
enhanced_bq_manager = None