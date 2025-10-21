# QdrantLoinc

A semantic search and management system for LOINC (Logical Observation Identifiers Names and Codes) using Qdrant vector database and AI-powered embeddings.

## Overview

QdrantLoinc transforms raw LOINC data into semantic vectors enabling natural language search for medical laboratory tests and observations. The system integrates:

- **LOINC Data Processing**: Fetch and process LOINC codes from CSV files and web sources
- **Vector Embeddings**: Generate medical-domain embeddings using Ollama with MedCPT model
- **Semantic Search**: Store and search embeddings in Qdrant vector database
- **REST API**: FastAPI-based API for searching and managing LOINC codes

## Features

- Semantic search for LOINC codes using natural language queries
- Batch processing with error recovery and checkpointing
- RESTful API for integration with other systems
- LOINC code collection/list management
- Docker-based service orchestration
- Comprehensive test suite
- Configurable via environment variables

## Quick Start

### Prerequisites

- Python 3.8+
- Docker and Docker Compose
- LOINC data files (download from loinc.org)

### Installation

1. Clone the repository:
```bash
git clone https://github.com/DeeNihl/QdrantLoinc.git
cd QdrantLoinc
```

2. Create and activate virtual environment:
```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Configure environment (optional):
```bash
cp .env.example .env
# Edit .env with your settings
```

### Setup LOINC Data

1. Download LOINC data from [loinc.org](https://loinc.org)
2. Extract to `./LOINC/` directory
3. Ensure the following files exist:
   - `./LOINC/Loinc/LoincTableCore/LoincTableCore.csv`
   - `./LOINC/Loinc/AccessoryFiles/PartFile/Part.csv`

### Start Services

```bash
# Start Docker containers (Qdrant and Ollama)
python check_services.py

# Process LOINC data and create embeddings
python process_loinc.py

# Start API server
python api.py
```

The API will be available at `http://localhost:8000`

## Configuration

Configuration is managed through environment variables. Copy `.env.example` to `.env` and customize:

### Key Configuration Options

```bash
# Paths
LOINC_CSV_PATH=./LOINC/Loinc/LoincTableCore/LoincTableCore.csv
PART_CSV_PATH=./LOINC/Loinc/AccessoryFiles/PartFile/Part.csv

# Ollama Configuration
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=oscardp96/medcpt-article
EMBEDDING_DIM=768

# Qdrant Configuration
QDRANT_HOST=localhost
QDRANT_PORT=6333
QDRANT_COLLECTION_NAME=loinc

# Processing
BATCH_SIZE=100
CHECKPOINT_INTERVAL=1000

# Logging
LOG_LEVEL=INFO
```

See `.env.example` for all available options.

## API Usage

### API Documentation

Interactive API documentation is available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Example API Calls

**Search for LOINC codes:**
```bash
curl -X POST "http://localhost:8000/api/search" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "glucose blood test",
    "limit": 10,
    "min_score": 0.7
  }'
```

**Get specific LOINC code:**
```bash
curl "http://localhost:8000/api/codes/10001-1"
```

**Create a LOINC list:**
```bash
curl -X POST "http://localhost:8000/api/lists" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Diabetes Panel",
    "description": "Common tests for diabetes monitoring"
  }'
```

**Add codes to list:**
```bash
curl -X POST "http://localhost:8000/api/lists/Diabetes Panel/codes" \
  -H "Content-Type: application/json" \
  -d '{
    "codes": ["10001-1", "2339-0"]
  }'
```

## Error Recovery

The system includes automatic error recovery and checkpointing:

- **Checkpointing**: Progress is saved every N records (configurable)
- **Resume from Failure**: Automatically resumes from last checkpoint
- **Retry Logic**: Failed operations are retried with exponential backoff
- **Graceful Degradation**: Continues processing even if individual records fail

Checkpoint files are stored in `./checkpoints/`

## Project Structure

```
QdrantLoinc/
├── api.py                      # FastAPI REST API
├── config.py                   # Configuration management
├── process_loinc.py            # LOINC processing with embeddings
├── generate_loinc_docs.py      # Generate markdown documentation
├── check_services.py           # Docker service management
├── loinc_tools.py              # LOINC fetching utilities
├── requirements.txt            # Python dependencies
├── .env.example                # Environment configuration template
├── tests/                      # Test suite
│   ├── conftest.py            # Pytest fixtures
│   ├── test_api.py            # API tests
│   ├── test_config.py         # Configuration tests
│   ├── test_process_loinc.py  # Processing tests
│   └── test_check_services.py # Service tests
└── docs/                      # Documentation
```

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/test_api.py

# Run specific test
pytest tests/test_api.py::TestSearchEndpoints::test_search_loinc_success
```

### Code Quality

```bash
# Type checking (if using mypy)
mypy *.py

# Linting (if using flake8)
flake8 *.py
```

## Architecture

### Data Flow

```
LOINC Data Sources (loinc.org + CSV)
        ↓
    loinc_tools.py (fetch & process)
        ↓
    generate_loinc_docs.py (structure into blocks)
        ↓
    process_loinc.py (generate embeddings)
        ↓
    Ollama Service (encode text → 768-d vectors)
        ↓
    Qdrant Database (store & search vectors)
        ↓
    FastAPI (REST API endpoints)
```

### Technology Stack

- **Python 3.8+**: Core language
- **Qdrant**: Vector similarity search database
- **Ollama**: Local LLM inference with MedCPT model
- **FastAPI**: Modern web framework for APIs
- **Docker**: Container orchestration
- **Pytest**: Testing framework

## Troubleshooting

### Services Won't Start

```bash
# Check Docker is running
docker ps

# Manually start services
docker run -d -p 6333:6333 -p 6334:6334 \
  -v $(pwd)/data:/qdrant/storage \
  --name qdrant qdrant/qdrant

docker run -d -p 11434:11434 \
  --name ollama-medcpt deenihl/ollama-medcpt
```

### LOINC CSV Not Found

Ensure LOINC data is in the correct location:
```bash
ls -la LOINC/Loinc/LoincTableCore/LoincTableCore.csv
```

If not, set custom path in `.env`:
```bash
LOINC_CSV_PATH=/path/to/your/LoincTableCore.csv
```

### Embedding Generation Fails

Check Ollama service:
```bash
curl http://localhost:11434/api/tags
```

If not responding, restart:
```bash
docker restart ollama-medcpt
```

### View Configuration

```bash
python config.py
```

## Performance Optimization

- **Batch Size**: Increase `BATCH_SIZE` for faster processing (uses more memory)
- **Checkpoint Interval**: Adjust `CHECKPOINT_INTERVAL` to balance safety vs. performance
- **Embedding Dimensions**: 768-d vectors provide good balance of accuracy and speed

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes with tests
4. Ensure all tests pass: `pytest`
5. Submit a pull request

## License

See LICENSE file for details.

## References

- [LOINC Official Site](https://loinc.org)
- [Qdrant Documentation](https://qdrant.tech/documentation/)
- [Ollama Documentation](https://ollama.ai/)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)

## Support

For issues and questions:
- Open an issue on GitHub
- Review existing documentation in `/docs`
- Check the troubleshooting section above

## Acknowledgments

- LOINC is developed and maintained by Regenstrief Institute
- MedCPT model by oscardp96
- Built with Qdrant, Ollama, and FastAPI
