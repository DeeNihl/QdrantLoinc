# Changelog

All notable changes to QdrantLoinc will be documented in this file.

## [2.0.0] - 2025-10-21

### Added - Critical Improvements

#### Configuration Management
- **config.py**: Centralized configuration management system
  - Environment variable support via python-dotenv
  - Sensible defaults for all settings
  - Path validation and directory auto-creation
  - Configuration validation and debugging utilities
- **.env.example**: Template for environment configuration
- **Portable paths**: Eliminated all hardcoded paths for cross-platform compatibility

#### Error Recovery & Reliability
- **Checkpointing system**: Automatic progress saving
  - Resume processing from last successful checkpoint
  - Configurable checkpoint intervals
  - Checkpoint files stored in `./checkpoints/`
- **Retry logic**: Exponential backoff for failed operations
  - Embedding generation retries
  - Qdrant upsert retries
  - Configurable retry attempts and delays
- **Field validation**: Verify required CSV fields before processing
- **Graceful error handling**: Continue processing despite individual record failures
- **Comprehensive logging**: Replace print statements with proper logging module
  - Configurable log levels
  - File and console output
  - Structured error reporting

#### REST API (FastAPI)
- **api.py**: Production-ready REST API with OpenAPI documentation
  - `/api/search`: Semantic search for LOINC codes
  - `/api/codes/{code}`: Get specific LOINC code details
  - `/api/codes`: List LOINC codes with pagination
  - `/api/lists`: Create and manage LOINC code collections
  - `/health`: Service health check endpoint
- **Pydantic models**: Type-safe request/response validation
- **CORS middleware**: Cross-origin request support
- **Interactive documentation**: Auto-generated Swagger UI and ReDoc

#### Comprehensive Test Suite
- **tests/**: Full test coverage with pytest
  - `test_config.py`: Configuration management tests
  - `test_process_loinc.py`: LOINC processing tests
  - `test_api.py`: API endpoint tests
  - `test_check_services.py`: Docker service management tests
  - `test_generate_loinc_docs.py`: Documentation generation tests
  - `conftest.py`: Shared fixtures and test utilities
- **Test coverage**: Unit and integration tests for all modules
- **Mock fixtures**: Isolated testing without external dependencies
- **CI-ready**: Tests can run in continuous integration environments

### Changed

#### process_loinc.py
- **Complete rewrite** with object-oriented design
- `LoincProcessor` class for better organization
- Checkpoint loading and saving
- Field validation before processing
- Batch upsert with retry logic
- Progress tracking and reporting
- Configuration-driven (no hardcoded values)
- Proper logging instead of print statements
- Type hints for better code clarity

#### check_services.py
- Configuration-driven Docker management
- Better error handling and logging
- Health check validation
- Restart policies for containers
- Dynamic port and volume configuration

#### generate_loinc_docs.py
- Configuration-driven paths
- Better error handling
- Flexible input/output directory support
- Row validation and skipping
- Proper logging

### Improved

#### Code Quality
- **Type hints**: Added throughout codebase
- **Docstrings**: Comprehensive documentation for all modules and functions
- **Error handling**: Consistent exception handling patterns
- **Logging**: Structured logging replacing print statements
- **Modularity**: Better separation of concerns

#### Documentation
- **README.md**: Complete rewrite with:
  - Quick start guide
  - Configuration documentation
  - API usage examples
  - Troubleshooting guide
  - Architecture diagrams
  - Development guidelines
- **CHANGELOG.md**: This file
- **Inline comments**: Better code documentation

#### Dependencies
- **requirements.txt**: Updated with proper version constraints
  - FastAPI and uvicorn for API
  - python-dotenv for configuration
  - pytest ecosystem for testing
  - Removed unused dependencies (pandas, sentence-transformers, jsonschema)

#### Project Structure
- **.gitignore**: Updated to include new directories
  - `/data/`, `/output/`, `/checkpoints/`, `/logs/`
- **Directory organization**: Clear separation of concerns
  - Tests in dedicated directory
  - Configuration centralized
  - Logs and checkpoints separated

### Fixed

#### Critical Bugs
- **Hardcoded paths**: All absolute paths replaced with configurable options
- **No error recovery**: Added comprehensive checkpoint and retry system
- **Missing API**: Implemented full REST API as per PRD requirements
- **No tests**: Created comprehensive test suite

#### Major Issues
- **Silent failures**: All errors now logged and reported
- **No resume capability**: Can now resume from checkpoints
- **No validation**: Field validation before processing
- **Connection failures**: Retry logic for network issues

#### Design Issues
- **Print-based logging**: Replaced with proper logging module
- **No type safety**: Added type hints throughout
- **Inconsistent error handling**: Standardized exception handling
- **Hardcoded configuration**: All settings now configurable

### Removed
- Unused dependencies from requirements.txt:
  - pandas (not used in codebase)
  - sentence-transformers (using Ollama instead)
  - jsonschema (not utilized)
  - pathlib (built into Python 3.4+)

### Technical Debt Addressed

1. Configuration Management: ✅ Resolved
2. Error Recovery: ✅ Resolved
3. API Layer: ✅ Implemented
4. Test Coverage: ✅ Implemented
5. Logging: ✅ Improved
6. Documentation: ✅ Updated
7. Type Safety: ✅ Enhanced
8. Portability: ✅ Fixed

### Migration Guide

For users upgrading from v1.x:

1. **Update dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Create environment configuration**:
   ```bash
   cp .env.example .env
   # Edit .env with your paths
   ```

3. **Update imports** (if using as library):
   ```python
   # Old
   from process_loinc import main

   # New
   from process_loinc import LoincProcessor
   processor = LoincProcessor()
   ```

4. **Use new API** instead of direct script execution:
   ```bash
   # Start API server
   python api.py

   # Use REST endpoints instead of running scripts
   curl -X POST http://localhost:8000/api/search -d '{"query": "glucose"}'
   ```

### Breaking Changes

- `process_loinc.py`: Main logic moved to `LoincProcessor` class
- Configuration: Now requires `config.py` import
- Paths: Must be configured via environment variables or config
- Dependencies: Removed unused packages from requirements

### Performance Improvements

- Configurable batch sizes for optimal memory usage
- Checkpoint intervals to balance safety vs. performance
- Retry logic prevents complete restarts on transient failures
- Connection pooling for HTTP requests

### Security Improvements

- Environment-based configuration (secrets not in code)
- Input validation on all API endpoints
- Proper error messages (no stack traces to users)
- CORS configuration for API security

---

## [1.0.0] - Previous Version

### Initial Release
- Basic LOINC data fetching
- CSV processing
- Qdrant integration
- Ollama embedding generation
- Simple document generation
- Docker service management

### Known Issues (Resolved in 2.0.0)
- Hardcoded paths
- No error recovery
- No API layer
- No tests
- Limited configuration
- Print-based logging
