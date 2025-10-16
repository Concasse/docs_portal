# Flow Logic Understanding - Document Portal

## Project Overview

This document provides a comprehensive understanding of the Document Portal application's flow logic. The Document Portal is a FastAPI-based web application that provides three main functionalities:
1. **Document Analysis** - Extract metadata and summaries from documents
2. **Document Comparison** - Compare two documents and generate comparison reports
3. **Document Chat** - RAG-based conversational interface for document queries

## Application Architecture

### Core Components
- **FastAPI Backend** (`api/main.py`) - Main API server with endpoints
- **Document Ingestion** (`src/document_ingestion/`) - Handles document processing and FAISS indexing
- **Document Analyzer** (`src/document_analyzer/`) - Extracts metadata using LLM
- **Document Comparator** (`src/document_compare/`) - Compares documents using LLM
- **Document Chat** (`src/document_chat/`) - RAG-based conversational retrieval
- **Utils** - Model loading, configuration, file operations
- **Configuration** - YAML-based configuration management

## Step-by-Step Application Flow

### 1. Application Initialization Flow

```mermaid
graph TD
    A[Docker Container Starts] --> B[Load Python 3.10 Environment]
    B --> C[Install Dependencies]
    C --> D[Copy Application Files]
    D --> E[Start FastAPI with Uvicorn]
    E --> F[Initialize FastAPI App]
    F --> G[Mount Static Files]
    G --> H[Load Templates]
    H --> I[Configure CORS Middleware]
    I --> J[Application Ready]
```

**Detailed Steps:**
1. **Docker Initialization** (`Dockerfile:1-29`)
   - Use Python 3.10-slim base image
   - Install OS dependencies (build-essential, poppler-utils)
   - Copy requirements.txt and install Python packages
   - Copy application files to `/app`
   - Expose port 8080
   - Start FastAPI with `uvicorn api.main:app --host 0.0.0.0 --port 8080 --reload`

2. **FastAPI Application Setup** (`api/main.py:26-39`)
   - Create FastAPI instance with title "Document Portal API"
   - Set up static files serving from `/static` directory
   - Configure Jinja2 templates from `/templates` directory
   - Add CORS middleware to allow all origins, methods, and headers

3. **Configuration Loading** (`utils/config_loader.py:11-28`)
   - Load configuration from `config/config.yaml`
   - Resolve configuration path relative to project root
   - Parse YAML configuration for models, embeddings, and retriever settings

### 2. Document Analysis Flow

```mermaid
graph TD
    A[User Uploads Document] --> B[POST /analyze Endpoint]
    B --> C[Create DocHandler Instance]
    C --> D[Save PDF to Session Directory]
    D --> E[Extract Text from PDF]
    E --> F[Initialize DocumentAnalyzer]
    F --> G[Load LLM Model]
    G --> H[Create Analysis Chain]
    H --> I[Process Document with LLM]
    I --> J[Return Structured Metadata]
    J --> K[Send JSON Response]
```

**Detailed Steps:**
1. **Endpoint Trigger** (`api/main.py:54-66`)
   - Receive POST request to `/analyze` with file upload
   - Wrap uploaded file with `FastAPIFileAdapter`

2. **Document Processing** (`src/document_ingestion/data_ingestion.py:177-220`)
   - Create `DocHandler` instance with session-based storage
   - Generate unique session ID for analysis
   - Create session directory under `data/document_analysis/{session_id}`
   - Save uploaded PDF to session directory
   - Extract text from PDF using PyMuPDF (fitz) page by page

3. **Analysis Pipeline** (`src/document_analyzer/data_analysis.py:12-54`)
   - Initialize `DocumentAnalyzer` with LLM model from `ModelLoader`
   - Create JSON output parser for structured metadata extraction
   - Load document analysis prompt from `PROMPT_REGISTRY`
   - Build LCEL chain: `prompt | llm | fixing_parser`
   - Process document text to extract metadata and summary
   - Return structured JSON response with analysis results

### 3. Document Comparison Flow

```mermaid
graph TD
    A[User Uploads Two Documents] --> B[POST /compare Endpoint]
    B --> C[Create DocumentComparator Instance]
    C --> D[Save Both PDFs to Session Directory]
    D --> E[Extract Text from Both Documents]
    E --> F[Combine Document Contents]
    F --> G[Initialize DocumentComparatorLLM]
    G --> H[Process Comparison with LLM]
    H --> I[Generate Comparison DataFrame]
    I --> J[Return Comparison Results]
    J --> K[Send JSON Response with Session ID]
```

**Detailed Steps:**
1. **Endpoint Trigger** (`api/main.py:70-85`)
   - Receive POST request to `/compare` with two file uploads (reference and actual)
   - Wrap both files with `FastAPIFileAdapter`

2. **Document Processing** (`src/document_ingestion/data_ingestion.py:222-285`)
   - Create `DocumentComparator` instance with session-based storage
   - Generate unique session ID for comparison
   - Save both PDFs to session directory under `data/document_compare/{session_id}`
   - Extract text from both documents using PyMuPDF
   - Combine both document contents with labels for comparison

3. **Comparison Pipeline** (`src/document_compare/document_comparator.py`)
   - Initialize `DocumentComparatorLLM` with LLM model
   - Process combined document text to identify differences
   - Generate structured comparison results
   - Return DataFrame with comparison data and session ID

### 4. Document Chat (RAG) Flow

#### 4.1 Index Building Flow

```mermaid
graph TD
    A[User Uploads Documents for Chat] --> B[POST /chat/index Endpoint]
    B --> C[Create ChatIngestor Instance]
    C --> D[Generate Session ID]
    D --> E[Save Uploaded Files to Session Directory]
    E --> F[Load and Split Documents]
    F --> G[Initialize FAISSManager]
    G --> H[Create or Load FAISS Index]
    H --> I[Generate Embeddings]
    I --> J[Store Document Chunks in Vector Store]
    J --> K[Save Index to Disk]
    K --> L[Return Session ID]
```

**Detailed Steps:**
1. **Endpoint Trigger** (`api/main.py:89-117`)
   - Receive POST request to `/chat/index` with multiple file uploads
   - Extract parameters: session_id, use_session_dirs, chunk_size, chunk_overlap, k
   - Wrap uploaded files with `FastAPIFileAdapter`

2. **Document Ingestion** (`src/document_ingestion/data_ingestion.py:101-174`)
   - Create `ChatIngestor` instance with session-based or shared storage
   - Generate session ID if not provided
   - Create temporary directory for uploaded files under `data/{session_id}`
   - Create FAISS index directory under `faiss_index/{session_id}`
   - Save uploaded files to temporary directory

3. **Document Processing** (`src/document_ingestion/data_ingestion.py:137-173`)
   - Load documents using appropriate loaders (PyPDFLoader, Docx2txtLoader, TextLoader)
   - Split documents into chunks using `RecursiveCharacterTextSplitter`
   - Initialize `FAISSManager` for vector store management
   - Load or create FAISS index with document embeddings
   - Add document chunks to vector store
   - Save index to disk for persistence

#### 4.2 Query Processing Flow

```mermaid
graph TD
    A[User Submits Question] --> B[POST /chat/query Endpoint]
    B --> C[Validate Session ID]
    C --> D[Load FAISS Index from Disk]
    D --> E[Initialize ConversationalRAG]
    E --> F[Build LCEL RAG Chain]
    F --> G[Contextualize Question with History]
    G --> H[Retrieve Relevant Documents]
    H --> I[Generate Answer with Context]
    I --> J[Return Response]
```

**Detailed Steps:**
1. **Endpoint Trigger** (`api/main.py:121-154`)
   - Receive POST request to `/chat/query` with question and session parameters
   - Validate session ID if using session directories
   - Construct FAISS index path from session ID

2. **RAG Pipeline Initialization** (`src/document_chat/retrieval.py:48-89`)
   - Create `ConversationalRAG` instance with session ID
   - Load FAISS vector store from disk using embeddings
   - Create retriever with similarity search (k documents)
   - Build LCEL chain for conversational RAG

3. **LCEL Chain Construction** (`src/document_chat/retrieval.py:135-165`)
   - **Question Rewriting**: Contextualize user question using chat history
   - **Document Retrieval**: Search FAISS index for relevant chunks
   - **Answer Generation**: Combine context and question to generate response
   - Chain structure: `{context, input, chat_history} | qa_prompt | llm | StrOutputParser()`

4. **Query Processing** (`src/document_chat/retrieval.py:92-117`)
   - Invoke RAG chain with user question and chat history
   - Process through question contextualization
   - Retrieve relevant document chunks
   - Generate contextual answer
   - Return response with session metadata

### 5. Model Loading and Configuration Flow

```mermaid
graph TD
    A[Application Starts] --> B[Load Configuration YAML]
    B --> C[Initialize ModelLoader]
    C --> D[Load Embedding Model]
    D --> E[Load LLM Model]
    E --> F[Configure Prompts]
    F --> G[Models Ready for Use]
```

**Detailed Steps:**
1. **Configuration Loading** (`utils/config_loader.py`)
   - Load `config/config.yaml` with model configurations
   - Parse embedding model settings (Google, AWS, OpenAI)
   - Parse LLM settings (Groq, AWS, temperature, tokens)

2. **Model Initialization** (`utils/model_loader.py`)
   - Load embedding model based on configuration
   - Load LLM model based on configuration
   - Handle authentication and API key management
   - Return initialized models for use across components

### 6. Session Management Flow

```mermaid
graph TD
    A[User Action] --> B[Generate/Validate Session ID]
    B --> C[Create Session Directory]
    C --> D[Store Files in Session Directory]
    D --> E[Process Documents]
    E --> F[Store Results in Session Directory]
    F --> G[Return Session ID to Client]
    G --> H[Client Uses Session ID for Subsequent Requests]
```

**Session Management Features:**
- **Unique Session IDs**: Generated using UUID for each user interaction
- **Isolated Storage**: Each session gets dedicated directories
- **Persistent Results**: Documents and indexes stored per session
- **Session Cleanup**: Optional cleanup of old sessions

### 7. Error Handling and Logging Flow

```mermaid
graph TD
    A[Operation Starts] --> B[Try Block Execution]
    B --> C{Success?}
    C -->|Yes| D[Log Success]
    C -->|No| E[Catch Exception]
    E --> F[Log Error]
    F --> G[Raise HTTPException]
    G --> H[Return Error Response]
    D --> I[Continue Processing]
```

**Error Handling Strategy:**
- **Custom Exceptions**: `DocumentPortalException` for application-specific errors
- **Structured Logging**: `CustomLogger` for consistent log formatting
- **HTTP Exception Mapping**: Convert application errors to appropriate HTTP responses
- **Graceful Degradation**: Handle missing files, model loading failures, etc.

## Key Data Flows

### Document Upload Processing
1. **File Reception** → **Validation** → **Session Creation** → **File Storage** → **Text Extraction** → **Processing** → **Response**

### FAISS Index Management
1. **Document Ingestion** → **Text Splitting** → **Embedding Generation** → **Vector Storage** → **Index Persistence** → **Retrieval Ready**

### RAG Query Processing
1. **Question Reception** → **History Contextualization** → **Document Retrieval** → **Context Integration** → **Answer Generation** → **Response Delivery**

## Configuration Dependencies

### Required Environment Variables
- `UPLOAD_BASE`: Base directory for uploaded files (default: "data")
- `FAISS_BASE`: Base directory for FAISS indexes (default: "faiss_index")
- `FAISS_INDEX_NAME`: Name of FAISS index file (default: "index")
- `CONFIG_PATH`: Path to configuration file (optional)

### Model Configuration
- **Embedding Models**: Google, AWS, OpenAI support
- **LLM Models**: Groq, AWS Bedrock support
- **Retriever Settings**: Top-k results, search parameters

## File System Structure

```
docs_portal/
├── api/
│   └── main.py                    # FastAPI application
├── src/
│   ├── document_ingestion/        # Document processing
│   ├── document_analyzer/         # Document analysis
│   ├── document_compare/          # Document comparison
│   └── document_chat/             # RAG chat functionality
├── utils/
│   ├── config_loader.py           # Configuration management
│   ├── model_loader.py            # Model initialization
│   ├── file_io.py                 # File operations
│   └── document_ops.py            # Document utilities
├── config/
│   └── config.yaml                # Application configuration
├── data/                          # Uploaded documents storage
├── faiss_index/                   # Vector indexes storage
├── static/                        # Static assets
├── templates/                     # HTML templates
├── logger/                        # Logging configuration
├── exception/                     # Custom exceptions
├── model/                         # Data models
├── prompt/                        # Prompt templates
└── requirements.txt               # Python dependencies
```

## Deployment Flow

### Docker Deployment
1. **Build Image**: `docker build -t docs-portal .`
2. **Run Container**: `docker run -p 8080:8080 docs-portal`
3. **Health Check**: Access `/health` endpoint
4. **UI Access**: Access `/` for web interface

### Development Mode
1. **Install Dependencies**: `pip install -r requirements.txt`
2. **Set Environment**: Configure API keys and settings
3. **Run Server**: `uvicorn api.main:app --reload`
4. **Access Application**: `http://localhost:8000`

## Security Considerations

1. **API Key Management**: Store credentials in environment variables
2. **File Upload Validation**: Validate file types and sizes
3. **Session Isolation**: Separate storage per user session
4. **CORS Configuration**: Configure appropriate origins in production
5. **Input Sanitization**: Validate user inputs and prompts

This flow logic documentation provides a comprehensive understanding of how the Document Portal application processes documents, manages sessions, and delivers AI-powered document analysis and chat capabilities.