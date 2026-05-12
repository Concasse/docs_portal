# Document Playground

A Python-based document portal that provides AI-powered document analysis, comparison, and RAG-based conversational chat. Built with FastAPI for the backend API, vanilla HTML/CSS/JS for the frontend, and LangChain for document processing with support for multiple LLM providers (Groq, AWS Bedrock).

The application enables users to upload PDF, DOCX, and TXT documents for structured metadata extraction, page-level comparison between document versions, and natural language Q&A over document collections using FAISS vector search and retrieval-augmented generation.

## Architecture

```mermaid
graph TB
    subgraph "Frontend"
        HTML["templates/index.html"]
        CSS["static/style.css"]
        JS["static/app.js"]
    end

    subgraph "API Layer"
        MAIN["api/main.py (App Factory)"]
        HEALTH["routers/health.py"]
        ANALYZE["routers/analyze.py"]
        COMPARE["routers/compare.py"]
        CHAT["routers/chat.py"]
    end

    subgraph "Services"
        DA["DocumentAnalyzer"]
        DC["DocumentComparatorLLM"]
        RAG["ConversationalRAG"]
        CI["ChatIngestor"]
    end

    subgraph "Infrastructure"
        DI["dependencies.py"]
        CFG["config_loader.py"]
        LOG["logger (structlog)"]
        ML["ModelLoader"]
    end

    JS -->|HTTP| MAIN
    MAIN --> HEALTH & ANALYZE & COMPARE & CHAT
    ANALYZE --> DA
    COMPARE --> DC
    CHAT --> RAG & CI
    DA & DC & RAG & CI --> ML
    DI --> CFG & LOG & ML
```

## Setup Instructions

### Prerequisites

- Python 3.10+
- pip

### Installation

```bash
# Clone the repository
git clone <repo-url>
cd docs_portal

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # for development

# Copy environment variables
cp .env.example .env  # Edit with your API keys
```

### Running the Application

```bash
# Start the API server
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

Visit `http://localhost:8000` for the web UI.

## Environment Variables

| Variable | Required | Description | Example |
|----------|----------|-------------|---------|
| `GROQ_API_KEY` | Yes | API key for Groq LLM provider | `gsk_abc123...` |
| `AWS_ACCESS_KEY_ID` | Conditional | AWS access key (if using AWS provider) | `AKIA...` |
| `AWS_SECRET_ACCESS_KEY` | Conditional | AWS secret key (if using AWS provider) | `wJalr...` |
| `AWS_REGION` | No | AWS region (default: us-east-1) | `us-east-1` |
| `LLM_PROVIDER` | No | LLM provider selection (default: aws) | `groq` or `aws` |
| `UPLOAD_BASE` | No | Upload directory (default: data) | `data` |
| `FAISS_BASE` | No | FAISS index directory (default: faiss_index) | `faiss_index` |
| `CONFIG_PATH` | No | Custom config file path | `config/config.yaml` |

## API Usage Examples

### Health Check

```bash
GET /health
```

Response:
```json
{"status": "ok", "service": "document-portal"}
```

### Analyze Document

```bash
POST /analyze
Content-Type: multipart/form-data
file: <PDF file>
```

Response:
```json
{
  "summary": ["Document discusses quarterly financial results..."],
  "title": "Q4 Financial Report",
  "author": "John Doe",
  "date_created": "2024-01-01",
  "last_modified_date": "2024-01-10",
  "publisher": "Acme Corp",
  "language": "English",
  "page_count": 12,
  "sentiment_tone": "Neutral"
}
```

### Compare Documents

```bash
POST /compare
Content-Type: multipart/form-data
reference: <PDF file>
actual: <PDF file>
```

Response:
```json
{
  "rows": [{"page": "1", "changes": "Title updated"}],
  "session_id": "session_20240115_103000_abc12345"
}
```

### Chat - Build Index

```bash
POST /chat/index
Content-Type: multipart/form-data
files: <file1>, <file2>
k: 5
chunk_size: 1000
```

Response:
```json
{"session_id": "session_20240115_103000_abc12345", "k": 5, "use_session_dirs": true}
```

### Chat - Query

```bash
POST /chat/query
Content-Type: multipart/form-data
question: "What is the main topic?"
session_id: "session_20240115_103000_abc12345"
k: 5
```

Response:
```json
{"answer": "The document discusses...", "session_id": "...", "k": 5, "engine": "LCEL-RAG"}
```

## Development

```bash
# Run tests
pytest

# Lint
ruff check .

# Format
ruff format .

# Type check
mypy src api utils
```
