"""
Tests for Docker service management.
"""
import pytest
from unittest.mock import patch, MagicMock
import docker
import check_services


def test_is_container_running_true(mock_docker_client):
    """Test checking if container is running."""
    result = check_services.is_container_running(mock_docker_client, 'test-container')
    assert result is True


def test_is_container_running_false(mock_docker_client):
    """Test checking non-running container."""
    mock_docker_client.containers.get.side_effect = docker.errors.NotFound("Not found")

    result = check_services.is_container_running(mock_docker_client, 'nonexistent')
    assert result is False


def test_is_container_running_error(mock_docker_client):
    """Test error handling when checking container."""
    mock_docker_client.containers.get.side_effect = Exception("Unexpected error")

    result = check_services.is_container_running(mock_docker_client, 'test')
    assert result is False


def test_start_qdrant_not_running(mock_docker_client):
    """Test starting Qdrant when not running."""
    mock_docker_client.containers.get.side_effect = docker.errors.NotFound("Not found")

    check_services.start_qdrant(mock_docker_client)

    mock_docker_client.containers.run.assert_called_once()
    call_args = mock_docker_client.containers.run.call_args

    # Verify correct image and container name
    assert call_args[0][0] == 'qdrant/qdrant' or call_args[1].get('image') == 'qdrant/qdrant'


def test_start_qdrant_already_running(mock_docker_client):
    """Test starting Qdrant when already running."""
    check_services.start_qdrant(mock_docker_client)

    # Should not attempt to start
    mock_docker_client.containers.run.assert_not_called()


def test_start_ollama_not_running(mock_docker_client):
    """Test starting Ollama when not running."""
    mock_docker_client.containers.get.side_effect = docker.errors.NotFound("Not found")

    check_services.start_ollama(mock_docker_client)

    mock_docker_client.containers.run.assert_called_once()
    call_args = mock_docker_client.containers.run.call_args

    # Verify correct image
    assert call_args[0][0] == 'deenihl/ollama-medcpt' or \
           call_args[1].get('image') == 'deenihl/ollama-medcpt'


def test_start_ollama_already_running(mock_docker_client):
    """Test starting Ollama when already running."""
    check_services.start_ollama(mock_docker_client)

    # Should not attempt to start
    mock_docker_client.containers.run.assert_not_called()


def test_main_success(mock_docker_client):
    """Test main function with successful service startup."""
    with patch('docker.from_env', return_value=mock_docker_client):
        # Should not raise any exceptions
        check_services.main()

        mock_docker_client.ping.assert_called_once()


def test_main_docker_not_available():
    """Test main function when Docker is not available."""
    with patch('docker.from_env', side_effect=docker.errors.DockerException("Docker not found")):

        with pytest.raises(docker.errors.DockerException):
            check_services.main()


def test_main_starts_both_services(mock_docker_client):
    """Test that main starts both Qdrant and Ollama."""
    mock_docker_client.containers.get.side_effect = docker.errors.NotFound("Not found")

    with patch('docker.from_env', return_value=mock_docker_client):
        check_services.main()

        # Should have attempted to start both containers
        assert mock_docker_client.containers.run.call_count == 2
