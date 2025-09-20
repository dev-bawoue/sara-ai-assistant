# Sara AI BigQuery Assistant 🤖📊

A sophisticated AI-powered FastAPI application that provides natural language querying capabilities for BigQuery tables using Google's Gemini AI.

## Features 🌟

- **AI-Powered Query Generation**: Ask questions in natural language and get SQL queries
- **Smart Query Execution**: Option to execute queries immediately or review before execution
- **Table Intelligence**: Deep understanding of your BigQuery table structure
- **RESTful API**: Clean, documented endpoints for all functionality
- **Security**: JWT-based authentication ready
- **Production Ready**: Docker support, health checks, and proper error handling

## Quick Start 🚀

### Prerequisites

- Python 3.8+
- Google Cloud Project with BigQuery API enabled
- Google Gemini API key
- BigQuery table: `precise-equator-274319.metadata.mixedtypesupdate`

### Installation

1. **Clone and Setup**

```bash
git clone <your-repo>
cd sara-ai-assistant
chmod +x run.sh
./run.sh
```

2. **Manual Setup (Alternative)**

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

3. **Using Docker**

```bash
docker build -t sara-ai .
docker run -p 8000:8000 --env-file .env sara-ai
```

### Environment Configuration

Ensure your `.env` file contains all required variables:

```env
PROJECT_ID=precise-equator-274319
GOOGLE_API_KEY=your-gemini-api-key
SECRET_KEY=your-secret-key
# ... other variables as provided
```

## API Usage 📡

### Base URL

- Local: `http://localhost:8000`
- Production: `https://sara-api-update-1024279616298.us-east1.run.app`

### Key Endpoints

#### 1. Generate SQL Query

```http
POST /query
Content-Type: application/json

{
    "question": "How many columns are in the table?",
    "execute_immediately": false
}
```

**Response:**

```json
{
  "sql_query": "SELECT COUNT(*) as column_count FROM INFORMATION_SCHEMA.COLUMNS WHERE table_name = 'mixedtypesupdate' AND table_schema = 'metadata'",
  "explanation": "This query counts the total number of columns in the table.",
  "should_execute": true,
  "results": null,
  "row_count": null
}
```

#### 2. Execute SQL Query

```http
POST /execute
Content-Type: application/json

{
    "sql_query": "SELECT COUNT(*) FROM `precise-equator-274319.metadata.mixedtypesupdate`"
}
```

#### 3. Get Table Information

```http
GET /table-info
```

#### 4. Get Sample Data

```http
GET /sample-data?limit=5
```

### Interactive Documentation

Visit `http://localhost:8000/docs` for Swagger UI documentation.

## AI Training & Capabilities 🧠

The AI is specifically trained on your table structure:

### Table Schema

- **Table**: `precise-equator-274319.metadata.mixedtypesupdate`
- **Columns**:
  - `Row` (INTEGER) - Row number/index
  - `ID` (STRING) - Unique identifier
  - `Name` (STRING) - Person's name
  - `Age` (INTEGER) - Person's age in years
  - `DateOfBirth` (DATE) - Person's date of birth
  - `Score` (FLOAT) - Numeric score value
  - `Active` (BOOLEAN) - Whether the record is active
  - `Description` (STRING) - Text description
  - `JoinDate` (TIMESTAMP) - Date and time when record was created

### Supported Query Types

1. **Schema Queries**

   - "How many columns are in the table?"
   - "What columns exist in the table?"
   - "Show me the data types of all columns"

2. **Data Analysis**

   - "How many rows are in the table?"
   - "Show me sample data"
   - "What's the age range of users?"
   - "How many active users are there?"

3. **Complex Queries**
   - "Find users older than 30"
   - "Show me users who joined this year"
   - "What's the average score by age group?"

### Example Interactions

```python
# Using the test client
python test_client.py
```

**Sample Questions & Responses:**

**Q:** "How many columns are in the table?"
**A:** Generates an INFORMATION_SCHEMA query and asks if you want to execute it.

**Q:** "Show me sample data"
**A:** Creates `SELECT * FROM table LIMIT 5` and can execute immediately.

**Q:** "Find all active users"
**A:** Generates `SELECT * FROM table WHERE Active = true`

## Testing 🧪

### Run Tests

```bash
# Make sure the server is running first
python main.py

# In another terminal, run tests
python test_client.py
```

### Manual Testing Examples

1. **Basic Health Check**

```bash
curl http://localhost:8000/health
```

2. **Generate Query**

```bash
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"question": "How many rows are in the table?"}'
```

3. **Execute Query**

```bash
curl -X POST "http://localhost:8000/execute" \
  -H "Content-Type: application/json" \
  -d '{"sql_query": "SELECT COUNT(*) as total FROM `precise-equator-274319.metadata.mixedtypesupdate`"}'
```

## Architecture 🏗️

### Components

- **FastAPI**: Web framework and API server
- **Google Gemini AI**: Natural language to SQL conversion
- **BigQuery Client**: Database connection and query execution
- **JWT Security**: Authentication and authorization
- **Pydantic Models**: Data validation and serialization

### Flow Diagram

```
User Question → AI Processing → SQL Generation → [User Approval] → BigQuery Execution → Results
```

### Security Features

- JWT token authentication
- Input validation with Pydantic
- SQL injection prevention
- CORS configuration
- Environment variable protection

## Deployment 🚀

### Local Development

```bash
uvicorn main:app --reload --port 8000
```

### Production Deployment

#### Using Docker

```bash
docker build -t sara-ai .
docker run -d -p 8000:8000 --env-file .env sara-ai
```

#### Using Google Cloud Run

```bash
gcloud run deploy sara-ai \
  --image gcr.io/your-project/sara-ai \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

### Environment Variables for Production

```env
ENVIRONMENT=production
PROJECT_ID=your-gcp-project
GOOGLE_API_KEY=your-gemini-api-key
# ... other production configs
```

## AI Training Details 🎯

### Training Methodology

The AI is trained using:

1. **Schema-Aware Prompts**: Complete table structure information
2. **Sample Query Patterns**: Pre-defined query templates
3. **Context-Rich Instructions**: Detailed BigQuery syntax rules
4. **Fallback Mechanisms**: Pattern matching for common queries

### Query Generation Process

1. **Question Analysis**: Parse user intent and keywords
2. **Schema Mapping**: Match question to table columns
3. **SQL Generation**: Create syntactically correct BigQuery SQL
4. **Validation**: Ensure query safety and correctness
5. **Execution Decision**: Determine if immediate execution is safe

### Supported Question Patterns

- **Count queries**: "How many...", "Count of..."
- **List queries**: "Show me...", "List all..."
- **Filter queries**: "Find users where...", "Get records with..."
- **Aggregate queries**: "Average of...", "Sum of...", "Maximum..."
- **Schema queries**: "What columns...", "Table structure..."

## Troubleshooting 🔧

### Common Issues

1. **BigQuery Connection Failed**

   - Verify PROJECT_ID in .env
   - Check Google Cloud credentials
   - Ensure BigQuery API is enabled

2. **AI Not Generating Queries**

   - Verify GOOGLE_API_KEY is correct
   - Check Gemini API quotas
   - Review question phrasing

3. **SQL Execution Errors**
   - Verify table name and schema
   - Check column names (case-sensitive)
   - Ensure proper BigQuery syntax

### Debug Mode

```bash
# Run with debug logging
PYTHONPATH=. python -m uvicorn main:app --log-level debug
```

### Health Checks

```bash
# Check API health
curl http://localhost:8000/health

# Check table connectivity
curl http://localhost:8000/table-info
```

## Advanced Usage 💡

### Custom Query Templates

Modify the `TABLE_METADATA` dictionary in `main.py` to add your own query patterns:

```python
"custom_queries": {
    "user_stats": f"SELECT COUNT(*) as total, AVG(Age) as avg_age FROM `{TABLE_NAME}` WHERE Active = true"
}
```

### Adding New Endpoints

```python
@app.get("/custom-analysis")
async def custom_analysis():
    # Your custom logic here
    pass
```

### Extending AI Capabilities

Update the `create_ai_prompt()` function to include:

- New question patterns
- Additional context
- Custom SQL examples

## API Reference 📚

### Authentication

All endpoints except `/health` and `/` require JWT authentication:

```http
Authorization: Bearer <your-jwt-token>
```

### Response Formats

#### Success Response

```json
{
    "sql_query": "SELECT ...",
    "explanation": "Description of what the query does",
    "should_execute": true,
    "results": [...],
    "row_count": 10
}
```

#### Error Response

```json
{
  "detail": "Error description",
  "status_code": 400
}
```

## Contributing 🤝

### Development Setup

1. Fork the repository
2. Create a feature branch
3. Install development dependencies
4. Write tests for new features
5. Submit a pull request

### Code Style

- Follow PEP 8
- Use type hints
- Add docstrings to functions
- Write comprehensive tests

## License 📄

This project is licensed under the MIT License - see the LICENSE file for details.

## Support 💬

For issues and questions:

1. Check the troubleshooting section
2. Review the API documentation at `/docs`
3. Create an issue in the repository
4. Contact the development team

---

**Built with ❤️ using FastAPI, Google Gemini AI, and BigQuery**
pip install google-cloud-dataplex google-cloud-bigquery google-generativeai fastapi uvicorn python-dotenv

.\toolbox.exe --prebuilt dataplex --address 127.0.0.1 --port 5001
