# RAG Studio - Backend API Service

This is the Python/Django API service for **RAG Studio**, a production-grade Retrieval-Augmented Generation (RAG) platform. It manages user settings, document chunking/ingestion, vector embedding generation, vector similarity searches, and LLM chat orchestration.

## Tech Stack
* **Runtime**: Python 3.13+
* **Framework**: Django & Django REST Framework (DRF)
* **Database**: PostgreSQL with `pgvector` extension
* **Task Queue**: Celery with Redis broker
* **LLM / Embeddings**: Google Gemini API (`gemini-2.5-flash`, `gemini-embedding-2`)
* **Parsers**: PyMuPDF (`fitz`), `python-docx`, Beautiful Soup, `trafilatura`

---

## Local Development Setup

### 1. Prerequisites
Ensure you have the following installed locally:
* Python 3.13+
* PostgreSQL with the `pgvector` extension
* Redis (running locally or in Docker)

### 2. Set Up Virtual Environment
Initialize a virtual environment in the `backend/` directory:
```bash
python -m venv venv
```

Activate the environment:
* **Windows (PowerShell)**:
  ```powershell
  .\venv\Scripts\activate
  ```
* **macOS/Linux**:
  ```bash
  source venv/bin/activate
  ```

### 3. Install Dependencies
Install all required python packages:
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Create a `.env` file in the `backend/rag_studio/` directory (or let settings fallback to local defaults):
```env
DB_NAME=rag_studio
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432
REDIS_URL=redis://localhost:6379/0
```

### 5. Run Database Migrations
Initialize schemas, users, document, and chat tables:
```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Create Superuser (Admin Portal)
Create a credentials profile to log in to the Django Admin portal:
```bash
python manage.py createsuperuser
```

### 7. Run the Web Server
Launch the development API server:
```bash
python manage.py runserver
```
The backend API is accessible at: `http://localhost:8000/api/` and the Admin interface is at `http://localhost:8000/admin/`.

---

## Asynchronous Task Workers (Celery)

Celery manages computationally intensive parse and vector-chunk generation tasks asynchronously.

Ensure your **Redis** server is running locally (e.g. at `redis://localhost:6379/0`), then run:

### Windows Systems (Special Flag)
On Windows, multiprocessing `prefork` queues are not supported by billiard. You **must** run the worker utilizing the `solo` pool:
```powershell
celery -A rag_studio worker --loglevel=info -P solo
```

### macOS / Linux Systems
On Unix environments, the standard prefork execution pool can be used:
```bash
celery -A rag_studio worker --loglevel=info
```

---

## Core Modules Architecture

* **`accounts/`**: Handle registration, token login (SimpleJWT), and user parameters (Workspace Settings).
* **`documents/`**: Parsing engine that converts PDF/Word files and URLs into chunks and uploads them.
* **`embeddings/`**: Integrates with the `gemini-embedding-2` model to scale vectors to `1536` dimensions.
* **`chat/`**: Implements similarity searches inside Postgres via `CosineDistance` annotations and maps prompt histories directly to the Gemini LLM REST endpoint.
