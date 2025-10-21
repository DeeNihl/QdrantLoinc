"""
Tests for LOINC processing functionality.
"""
import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock, call
import process_loinc


class TestLoincProcessor:
    """Test suite for LoincProcessor class."""

    def test_initialization(self, mock_ollama_client, mock_qdrant_client):
        """Test processor initialization."""
        with patch('process_loinc.ollama.Client', return_value=mock_ollama_client), \
             patch('process_loinc.QdrantClient', return_value=mock_qdrant_client):

            processor = process_loinc.LoincProcessor()

            assert processor.ollama_client is not None
            assert processor.qdrant_client is not None
            assert processor.last_processed_id == 0

    def test_load_checkpoint_exists(self, test_data_dir, mock_ollama_client, mock_qdrant_client):
        """Test loading existing checkpoint."""
        checkpoint_dir = test_data_dir / 'checkpoints'
        checkpoint_dir.mkdir(parents=True, exist_ok=True)
        checkpoint_file = checkpoint_dir / 'loinc_processing.json'

        checkpoint_data = {'last_processed_id': 42, 'collection': 'loinc'}
        checkpoint_file.write_text(json.dumps(checkpoint_data))

        with patch('process_loinc.ollama.Client', return_value=mock_ollama_client), \
             patch('process_loinc.QdrantClient', return_value=mock_qdrant_client), \
             patch('config.CHECKPOINT_DIR', checkpoint_dir):

            processor = process_loinc.LoincProcessor()
            assert processor.last_processed_id == 42

    def test_save_checkpoint(self, test_data_dir, mock_ollama_client, mock_qdrant_client):
        """Test saving checkpoint."""
        checkpoint_dir = test_data_dir / 'checkpoints'
        checkpoint_dir.mkdir(parents=True, exist_ok=True)

        with patch('process_loinc.ollama.Client', return_value=mock_ollama_client), \
             patch('process_loinc.QdrantClient', return_value=mock_qdrant_client), \
             patch('config.CHECKPOINT_DIR', checkpoint_dir):

            processor = process_loinc.LoincProcessor()
            processor.save_checkpoint(100)

            checkpoint_file = checkpoint_dir / 'loinc_processing.json'
            assert checkpoint_file.exists()

            with open(checkpoint_file) as f:
                data = json.load(f)
                assert data['last_processed_id'] == 100

    def test_get_embedding_success(self, mock_ollama_client, mock_qdrant_client):
        """Test successful embedding generation."""
        with patch('process_loinc.ollama.Client', return_value=mock_ollama_client), \
             patch('process_loinc.QdrantClient', return_value=mock_qdrant_client):

            processor = process_loinc.LoincProcessor()
            embedding = processor.get_embedding("test query")

            assert embedding is not None
            assert len(embedding) == 768
            mock_ollama_client.embed.assert_called_once()

    def test_get_embedding_retry_on_failure(self, mock_ollama_client, mock_qdrant_client):
        """Test embedding generation with retries."""
        # Fail twice, then succeed
        mock_ollama_client.embed.side_effect = [
            Exception("Network error"),
            Exception("Network error"),
            {"embedding": [0.1] * 768}
        ]

        with patch('process_loinc.ollama.Client', return_value=mock_ollama_client), \
             patch('process_loinc.QdrantClient', return_value=mock_qdrant_client), \
             patch('config.MAX_RETRIES', 3), \
             patch('config.RETRY_DELAY', 0.01):

            processor = process_loinc.LoincProcessor()
            embedding = processor.get_embedding("test query")

            assert embedding is not None
            assert mock_ollama_client.embed.call_count == 3

    def test_create_part_lookup(self, sample_part_csv, mock_ollama_client, mock_qdrant_client):
        """Test part lookup table creation."""
        with patch('process_loinc.ollama.Client', return_value=mock_ollama_client), \
             patch('process_loinc.QdrantClient', return_value=mock_qdrant_client), \
             patch('config.PART_CSV_PATH', sample_part_csv):

            processor = process_loinc.LoincProcessor()
            part_lookup = processor.create_part_lookup()

            assert len(part_lookup) > 0
            assert 'LP6802-3' in part_lookup
            assert part_lookup['LP6802-3'] == 'Mass Concentration'

    def test_create_part_lookup_missing_file(self, test_data_dir, mock_ollama_client, mock_qdrant_client):
        """Test part lookup with missing file."""
        with patch('process_loinc.ollama.Client', return_value=mock_ollama_client), \
             patch('process_loinc.QdrantClient', return_value=mock_qdrant_client), \
             patch('config.PART_CSV_PATH', test_data_dir / 'nonexistent.csv'):

            processor = process_loinc.LoincProcessor()
            part_lookup = processor.create_part_lookup()

            assert part_lookup == {}

    def test_create_collection_new(self, mock_ollama_client, mock_qdrant_client):
        """Test creating a new collection."""
        mock_qdrant_client.get_collections.return_value = MagicMock(collections=[])

        with patch('process_loinc.ollama.Client', return_value=mock_ollama_client), \
             patch('process_loinc.QdrantClient', return_value=mock_qdrant_client):

            processor = process_loinc.LoincProcessor()
            processor.create_collection()

            mock_qdrant_client.recreate_collection.assert_called_once()

    def test_create_collection_exists_with_checkpoint(self, mock_ollama_client, mock_qdrant_client):
        """Test resuming with existing collection."""
        mock_collection = MagicMock()
        mock_collection.name = 'loinc'
        mock_qdrant_client.get_collections.return_value = MagicMock(collections=[mock_collection])

        with patch('process_loinc.ollama.Client', return_value=mock_ollama_client), \
             patch('process_loinc.QdrantClient', return_value=mock_qdrant_client):

            processor = process_loinc.LoincProcessor()
            processor.last_processed_id = 100
            processor.create_collection()

            # Should not recreate if resuming
            mock_qdrant_client.recreate_collection.assert_not_called()

    def test_upsert_batch_success(self, mock_ollama_client, mock_qdrant_client):
        """Test successful batch upsert."""
        with patch('process_loinc.ollama.Client', return_value=mock_ollama_client), \
             patch('process_loinc.QdrantClient', return_value=mock_qdrant_client):

            processor = process_loinc.LoincProcessor()
            points = [MagicMock() for _ in range(10)]

            processor._upsert_batch(points)

            mock_qdrant_client.upsert.assert_called_once()

    def test_upsert_batch_retry(self, mock_ollama_client, mock_qdrant_client):
        """Test batch upsert with retries."""
        # Fail once, then succeed
        mock_qdrant_client.upsert.side_effect = [
            Exception("Connection error"),
            None
        ]

        with patch('process_loinc.ollama.Client', return_value=mock_ollama_client), \
             patch('process_loinc.QdrantClient', return_value=mock_qdrant_client), \
             patch('config.MAX_RETRIES', 3), \
             patch('config.RETRY_DELAY', 0.01):

            processor = process_loinc.LoincProcessor()
            points = [MagicMock() for _ in range(10)]

            processor._upsert_batch(points)

            assert mock_qdrant_client.upsert.call_count == 2

    def test_process_csv_missing_file(self, test_data_dir, mock_ollama_client, mock_qdrant_client):
        """Test processing with missing CSV file."""
        with patch('process_loinc.ollama.Client', return_value=mock_ollama_client), \
             patch('process_loinc.QdrantClient', return_value=mock_qdrant_client), \
             patch('config.LOINC_CSV_PATH', test_data_dir / 'nonexistent.csv'):

            processor = process_loinc.LoincProcessor()

            with pytest.raises(FileNotFoundError):
                processor.process_csv()

    def test_process_csv_success(self, sample_loinc_csv, sample_part_csv,
                                 mock_ollama_client, mock_qdrant_client):
        """Test successful CSV processing."""
        mock_collection = MagicMock()
        mock_collection.name = 'loinc'
        mock_qdrant_client.get_collections.return_value = MagicMock(collections=[])

        with patch('process_loinc.ollama.Client', return_value=mock_ollama_client), \
             patch('process_loinc.QdrantClient', return_value=mock_qdrant_client), \
             patch('config.LOINC_CSV_PATH', sample_loinc_csv), \
             patch('config.PART_CSV_PATH', sample_part_csv), \
             patch('config.BATCH_SIZE', 10):

            processor = process_loinc.LoincProcessor()
            processor.process_csv()

            # Should have created collection
            mock_qdrant_client.recreate_collection.assert_called_once()

            # Should have generated embeddings
            assert mock_ollama_client.embed.call_count > 0

            # Should have upserted data
            assert mock_qdrant_client.upsert.call_count > 0


def test_main_function(sample_loinc_csv, sample_part_csv, mock_ollama_client, mock_qdrant_client):
    """Test main entry point."""
    with patch('process_loinc.ollama.Client', return_value=mock_ollama_client), \
         patch('process_loinc.QdrantClient', return_value=mock_qdrant_client), \
         patch('config.LOINC_CSV_PATH', sample_loinc_csv), \
         patch('config.PART_CSV_PATH', sample_part_csv), \
         patch('config.print_config'):

        # Should not raise any exceptions
        process_loinc.main()
