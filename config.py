"""
Configuration management for QdrantLoinc

Loads configuration from environment variables with sensible defaults.
"""
import os
from pathlib import Path
from typing import Optional

# Determine project root
PROJECT_ROOT = Path(__file__).parent.resolve()

def get_env(key: str, default: Optional[str] = None, required: bool = False) -> str:
    """Get environment variable with optional default and requirement checking"""
    value = os.getenv(key, default)
    if required and value is None:
        raise ValueError(f"Required environment variable '{key}' is not set")
    return value

# Paths Configuration
LOINC_CSV_PATH = Path(get_env(
    'LOINC_CSV_PATH',
    str(PROJECT_ROOT / 'LOINC' / 'Loinc' / 'LoincTableCore' / 'LoincTableCore.csv')
))

PART_CSV_PATH = Path(get_env(
    'PART_CSV_PATH',
    str(PROJECT_ROOT / 'LOINC' / 'Loinc' / 'AccessoryFiles' / 'PartFile' / 'Part.csv')
))

INPUT_DIR = Path(get_env('INPUT_DIR', str(PROJECT_ROOT / 'input')))
OUTPUT_DIR = Path(get_env('OUTPUT_DIR', str(PROJECT_ROOT / 'output')))
DATA_DIR = Path(get_env('DATA_DIR', str(PROJECT_ROOT / 'data')))
CHECKPOINT_DIR = Path(get_env('CHECKPOINT_DIR', str(PROJECT_ROOT / 'checkpoints')))

# Create directories if they don't exist
for directory in [INPUT_DIR, OUTPUT_DIR, DATA_DIR, CHECKPOINT_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

# Ollama Configuration
OLLAMA_HOST = get_env('OLLAMA_HOST', 'http://localhost:11434')
OLLAMA_MODEL = get_env('OLLAMA_MODEL', 'oscardp96/medcpt-article')
EMBEDDING_DIM = int(get_env('EMBEDDING_DIM', '768'))

# Qdrant Configuration
QDRANT_HOST = get_env('QDRANT_HOST', 'localhost')
QDRANT_PORT = int(get_env('QDRANT_PORT', '6333'))
QDRANT_COLLECTION_NAME = get_env('QDRANT_COLLECTION_NAME', 'loinc')

# Processing Configuration
BATCH_SIZE = int(get_env('BATCH_SIZE', '100'))
CHECKPOINT_INTERVAL = int(get_env('CHECKPOINT_INTERVAL', '1000'))

# Docker Configuration
DOCKER_QDRANT_IMAGE = get_env('DOCKER_QDRANT_IMAGE', 'qdrant/qdrant')
DOCKER_OLLAMA_IMAGE = get_env('DOCKER_OLLAMA_IMAGE', 'deenihl/ollama-medcpt')
DOCKER_QDRANT_CONTAINER = get_env('DOCKER_QDRANT_CONTAINER', 'qdrant')
DOCKER_OLLAMA_CONTAINER = get_env('DOCKER_OLLAMA_CONTAINER', 'ollama-medcpt')

# Logging Configuration
LOG_LEVEL = get_env('LOG_LEVEL', 'INFO')
LOG_FILE = Path(get_env('LOG_FILE', str(PROJECT_ROOT / 'logs' / 'qdrantloinc.log')))
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

# Retry Configuration
MAX_RETRIES = int(get_env('MAX_RETRIES', '3'))
RETRY_DELAY = float(get_env('RETRY_DELAY', '1.0'))

def validate_config():
    """Validate critical configuration paths and settings"""
    errors = []

    # Check if LOINC CSV exists
    if not LOINC_CSV_PATH.exists():
        errors.append(f"LOINC CSV not found at: {LOINC_CSV_PATH}")

    # Check if Part CSV exists
    if not PART_CSV_PATH.exists():
        errors.append(f"Part CSV not found at: {PART_CSV_PATH}")

    if errors:
        raise FileNotFoundError("Configuration validation failed:\n" + "\n".join(errors))

    return True

def print_config():
    """Print current configuration for debugging"""
    print("=" * 60)
    print("QdrantLoinc Configuration")
    print("=" * 60)
    print(f"Project Root: {PROJECT_ROOT}")
    print(f"\nPaths:")
    print(f"  LOINC CSV: {LOINC_CSV_PATH}")
    print(f"  Part CSV: {PART_CSV_PATH}")
    print(f"  Input Dir: {INPUT_DIR}")
    print(f"  Output Dir: {OUTPUT_DIR}")
    print(f"  Data Dir: {DATA_DIR}")
    print(f"  Checkpoint Dir: {CHECKPOINT_DIR}")
    print(f"\nOllama:")
    print(f"  Host: {OLLAMA_HOST}")
    print(f"  Model: {OLLAMA_MODEL}")
    print(f"  Embedding Dim: {EMBEDDING_DIM}")
    print(f"\nQdrant:")
    print(f"  Host: {QDRANT_HOST}")
    print(f"  Port: {QDRANT_PORT}")
    print(f"  Collection: {QDRANT_COLLECTION_NAME}")
    print(f"\nProcessing:")
    print(f"  Batch Size: {BATCH_SIZE}")
    print(f"  Checkpoint Interval: {CHECKPOINT_INTERVAL}")
    print(f"  Max Retries: {MAX_RETRIES}")
    print("=" * 60)

if __name__ == "__main__":
    print_config()
    try:
        validate_config()
        print("\n✓ Configuration validation passed")
    except FileNotFoundError as e:
        print(f"\n✗ Configuration validation failed:\n{e}")
