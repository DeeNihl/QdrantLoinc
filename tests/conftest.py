"""
Pytest configuration and shared fixtures for QdrantLoinc tests.
"""
import os
import tempfile
from pathlib import Path
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture(scope="session")
def test_data_dir():
    """Create a temporary directory for test data."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_loinc_csv(test_data_dir):
    """Create a sample LOINC CSV file for testing."""
    csv_content = """LOINC_NUM,COMPONENT,PROPERTY,TIME_ASPCT,SYSTEM,SCALE_TYP,METHOD_TYP,CLASS,CLASSTYPE,LONG_COMMON_NAME,SHORTNAME,EXTERNAL_COPYRIGHT_NOTICE,STATUS
10001-1,Glucose,MCnc,Pt,Bld,Qn,Test Strip,CHEM,1,Glucose [Mass/volume] in Blood by Test strip,Glucose Bld Tstip-mCnc,,ACTIVE
2339-0,Glucose,MCnc,Pt,Ser/Plas,Qn,Hexokinase,CHEM,1,Glucose [Mass/volume] in Serum or Plasma,Glucose SerPl-mCnc,,ACTIVE
"""
    csv_file = test_data_dir / "loinc_test.csv"
    csv_file.write_text(csv_content)
    return csv_file


@pytest.fixture
def sample_part_csv(test_data_dir):
    """Create a sample Part CSV file for testing."""
    csv_content = """PartNumber,PartTypeName,PartName,PartDisplayName,Status
LP6802-3,PROPERTY,MCnc,Mass Concentration,ACTIVE
LP6960-1,TIME,Pt,Point in time,ACTIVE
LP7057-5,SYSTEM,Bld,Blood,ACTIVE
"""
    csv_file = test_data_dir / "part_test.csv"
    csv_file.write_text(csv_content)
    return csv_file


@pytest.fixture
def mock_config(test_data_dir, sample_loinc_csv, sample_part_csv):
    """Mock configuration for testing."""
    with patch('config.PROJECT_ROOT', test_data_dir), \
         patch('config.LOINC_CSV_PATH', sample_loinc_csv), \
         patch('config.PART_CSV_PATH', sample_part_csv), \
         patch('config.INPUT_DIR', test_data_dir / 'input'), \
         patch('config.OUTPUT_DIR', test_data_dir / 'output'), \
         patch('config.DATA_DIR', test_data_dir / 'data'), \
         patch('config.CHECKPOINT_DIR', test_data_dir / 'checkpoints'), \
         patch('config.LOG_FILE', test_data_dir / 'test.log'):
        yield


@pytest.fixture
def mock_ollama_client():
    """Mock Ollama client for testing."""
    mock = MagicMock()
    mock.embed.return_value = {
        "embedding": [0.1] * 768  # Mock 768-dimensional embedding
    }
    mock.list.return_value = []
    return mock


@pytest.fixture
def mock_qdrant_client():
    """Mock Qdrant client for testing."""
    mock = MagicMock()

    # Mock collections
    mock_collection = MagicMock()
    mock_collection.name = "loinc"
    mock.get_collections.return_value = MagicMock(collections=[mock_collection])

    # Mock search results
    mock_point = MagicMock()
    mock_point.payload = {
        "LOINC code": "10001-1",
        "Fully-Specified Name": "Glucose [Mass/volume] in Blood by Test strip",
        "Component": "Glucose",
        "Property": "MCnc",
        "Time": "Pt",
        "System": "Bld",
        "Scale": "Qn",
        "Method": "Test Strip"
    }
    mock_point.score = 0.95
    mock.search.return_value = [mock_point]

    # Mock scroll results
    mock.scroll.return_value = ([mock_point], None)

    return mock


@pytest.fixture
def mock_docker_client():
    """Mock Docker client for testing."""
    mock = MagicMock()

    # Mock container
    mock_container = MagicMock()
    mock_container.status = 'running'
    mock.containers.get.return_value = mock_container

    # Mock ping
    mock.ping.return_value = True

    return mock


@pytest.fixture(autouse=True)
def setup_test_env(monkeypatch):
    """Setup test environment variables."""
    monkeypatch.setenv('LOG_LEVEL', 'DEBUG')
    monkeypatch.setenv('BATCH_SIZE', '10')
    monkeypatch.setenv('CHECKPOINT_INTERVAL', '5')
