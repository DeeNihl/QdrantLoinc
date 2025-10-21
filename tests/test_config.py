"""
Tests for configuration management.
"""
import os
import pytest
from pathlib import Path
from unittest.mock import patch


def test_config_defaults():
    """Test that default configuration values are set correctly."""
    import config

    assert config.PROJECT_ROOT.exists()
    assert config.OLLAMA_HOST == os.getenv('OLLAMA_HOST', 'http://localhost:11434')
    assert config.QDRANT_HOST == os.getenv('QDRANT_HOST', 'localhost')
    assert config.QDRANT_PORT == int(os.getenv('QDRANT_PORT', '6333'))
    assert config.BATCH_SIZE > 0
    assert config.EMBEDDING_DIM == 768


def test_config_from_environment(monkeypatch):
    """Test that configuration respects environment variables."""
    monkeypatch.setenv('OLLAMA_HOST', 'http://test-ollama:11434')
    monkeypatch.setenv('QDRANT_PORT', '9999')
    monkeypatch.setenv('BATCH_SIZE', '50')

    # Reload config module
    import importlib
    import config
    importlib.reload(config)

    assert config.OLLAMA_HOST == 'http://test-ollama:11434'
    assert config.QDRANT_PORT == 9999
    assert config.BATCH_SIZE == 50


def test_config_directories_created(test_data_dir):
    """Test that configuration creates necessary directories."""
    with patch('config.PROJECT_ROOT', test_data_dir):
        import importlib
        import config
        importlib.reload(config)

        # Directories should be created
        assert config.INPUT_DIR.exists()
        assert config.OUTPUT_DIR.exists()
        assert config.DATA_DIR.exists()
        assert config.CHECKPOINT_DIR.exists()


def test_config_validation_missing_files(test_data_dir):
    """Test configuration validation with missing files."""
    import config

    with patch('config.LOINC_CSV_PATH', test_data_dir / 'nonexistent.csv'), \
         patch('config.PART_CSV_PATH', test_data_dir / 'nonexistent_part.csv'):

        with pytest.raises(FileNotFoundError):
            config.validate_config()


def test_config_print(capsys):
    """Test that config printing works without errors."""
    import config

    config.print_config()
    captured = capsys.readouterr()

    assert "QdrantLoinc Configuration" in captured.out
    assert "Project Root:" in captured.out
    assert "Ollama:" in captured.out
    assert "Qdrant:" in captured.out
