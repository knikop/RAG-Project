# RAG AI Engineering Platform

## Project Overview

This project is a Retrieval-Augmented Generation (RAG) platform developed for the Vanier College Data Mining Project (420-976-VA). The system retrieves relevant documents from a knowledge base, enriches prompts with contextual information, and generates grounded responses using Google's Gemini large language model.

The solution simulates a production-grade AI application by incorporating:

- Retrieval-Augmented Generation (RAG)
- Vector similarity search
- Gemini LLM integration
- Langfuse observability and evaluation
- Google Cloud Platform deployment
- Docker-based containerization

The platform is designed to provide accurate, context-aware answers while minimizing hallucinations through retrieval of relevant source documents. Based on the assignment requirements, the system includes document retrieval, Langfuse monitoring, and deployment through Cloud Run. 【1-63f936】

---

## Project Objectives

The project demonstrates the ability to:

- Build a complete RAG pipeline
- Implement embedding generation and vector search
- Integrate Gemini for grounded answer generation
- Monitor and evaluate performance using Langfuse
- Deploy a production-ready API on Google Cloud Platform
- Develop a reproducible and maintainable machine learning system

【1-63f936】

---

## Proposed Use Case

### AI & Data Science Knowledge Assistant

The recommended implementation is an AI and Data Science Knowledge Assistant capable of answering questions about:

- Artificial Intelligence
- Machine Learning
- Large Language Models (LLMs)
- Retrieval-Augmented Generation (RAG)
- MLOps
- Data Science Concepts
- Responsible AI

This domain provides access to abundant high-quality public documentation and supports straightforward evaluation of retrieval quality and answer accuracy.

---

## System Architecture

```text
                        User
                          |
                          v
                  +---------------+
                  |  FastAPI API  |
                  +---------------+
                          |
                          v
                +-------------------+
                |   Query Endpoint  |
                +-------------------+
                          |
              +-----------+------------+
              |                        |
              v                        v
      +----------------+      +----------------+
      |    ChromaDB    |      |    Langfuse    |
      |  Vector Store  |      | Observability  |
      +----------------+      +----------------+
              |
              v
      +----------------+
      | Gemini Embed   |
      +----------------+
              |
              v
      +----------------+
      | Gemini 2.5     |
      | Flash Model    |
      +----------------+
              |
              v
      +----------------+
      | Final Response |
      +----------------+
```

---

## Technology Stack

### Backend

- FastAPI
- Python 3.12+
- Uvicorn

### Large Language Model

- Gemini 2.5 Flash

### Embeddings

- Google Text Embedding Model (`text-embedding-004`)

### Vector Database

- ChromaDB

### Observability

- Langfuse

### Cloud Platform

- Google Cloud Platform (GCP)

### Deployment Services

- Cloud Run
- Artifact Registry
- Cloud Storage

### Containerization

- Docker

---

## Dataset

### Document Collection

The knowledge base consists of a minimum of 50 structured documents, including:

- Markdown files
- Technical articles
- Research summaries
- Documentation pages
- Educational resources

Example topics:

- RAG architectures
- Prompt engineering
- Gemini documentation
- Vector databases
- LangChain concepts
- MLOps best practices
- AI governance

Documents are stored within the `/knowledge` directory.

```text
knowledge/
├── doc_001.md
├── doc_002.md
├── doc_003.md
├── ...
└── doc_050.md
```

---

## RAG Pipeline Workflow

### Step 1: User Query

A user submits a question through the API.

Example:

```text
What is Retrieval-Augmented Generation?
```

### Step 2: Embedding Generation

The query is converted into an embedding vector using Google's embedding model.

### Step 3: Similarity Search

The query embedding is compared against stored document vectors within ChromaDB.

Top-K most relevant documents are retrieved.

### Step 4: Context Construction

Retrieved content is injected into a structured prompt containing:

- System instructions
- Retrieved context
- User question

### Step 5: Gemini Generation

Gemini generates a grounded response using the supplied context.

### Step 6: Logging & Evaluation

Langfuse records:

- User query
- Retrieved documents
- Prompt
- Model response
- Latency
- Evaluation metrics

---

## API Endpoints

### Health Check

```http
GET /health
```

Response:

```json
{
  "status": "healthy"
}
```

### Query Endpoint

```http
POST /query
```

Request:

```json
{
  "question": "What is Retrieval-Augmented Generation?"
}
```

Response:

```json
{
  "answer": "..."
}
```

---

## Langfuse Integration

The platform captures and visualizes:

- User queries
- Prompt traces
- Retrieved document chunks
- Model responses
- Retrieval performance
- Latency metrics
- Evaluation results

Langfuse screenshots included in the final report will demonstrate:

1. Dashboard Overview
2. Trace Visualization
3. Retrieval Logs
4. Evaluation Metrics
5. Performance Monitoring

These items are specifically required in the assignment. 【1-63f936】

---

## Cloud Deployment Architecture

```text
                    Google Cloud Platform
                    ----------------------

                    Cloud Storage
                          |
                          v
                  Document Repository
                          |
                          v
                    Cloud Run
                          |
                          v
                    FastAPI API
                          |
            +-------------+-------------+
            |                           |
            v                           v
        ChromaDB                   Gemini API
            |
            v
        Langfuse Cloud
```

---

## Docker Deployment

Build image:

```bash
docker build -t rag-platform .
```

Run locally:

```bash
docker run -p 8080:8080 rag-platform
```

Deploy to Cloud Run:

```bash
gcloud run deploy rag-platform
```

---

## Evaluation Strategy

### Test Set

A benchmark set of 20-30 questions will be used.

Examples:

```text
What is Retrieval-Augmented Generation?
How does vector similarity search work?
What is embedding generation?
What is Langfuse used for?
Why are vector databases important?
```

### Evaluation Metrics

| Metric | Description |
|----------|-------------|
| Retrieval Accuracy | Relevance of retrieved documents |
| Context Precision | Quality of context supplied to Gemini |
| Answer Accuracy | Correctness of generated responses |
| Latency | End-to-end response time |
| Hallucination Rate | Unsupported content in responses |

---

## Repository Structure

```text
rag-platform/
│
├── app/
│   ├── main.py
│   ├── routes/
│   ├── services/
│   └── utils/
│
├── knowledge/
│
├── chroma_db/
│
├── evaluation/
│
├── screenshots/
│
├── Dockerfile
│
├── requirements.txt
│
├── README.md
│
└── report/
```

---

## Future Improvements

Potential enhancements include:

- Hybrid retrieval (BM25 + vector search)
- Re-ranking models
- Multi-query retrieval
- Conversational memory
- Source citation generation
- User authentication
- Feedback-based evaluation

---

## Deliverables

The final submission includes:

### GitHub Repository

- Source code
- Dockerfile
- Documentation
- Deployment configuration
- Dataset or download instructions

### PDF Report

- Project overview
- Architecture diagram
- Pipeline explanation
- Langfuse screenshots
- Evaluation results
- Limitations and future work

### Public Cloud Run Endpoint

- `/query`
- `/health`

These deliverables satisfy the assignment requirements. 【1-63f936】

---

## Contributors

- Kunaal Atchamah
- Partner Name

---

## Academic Integrity

Generative AI tools were used to assist with software development, documentation, and project implementation. All AI usage is disclosed in accordance with Vanier College academic integrity requirements. 【1-63f936】