"""
Check and manage Docker services for QdrantLoinc.

Ensures Qdrant and Ollama containers are running, starting them if needed.
"""
import logging
import docker
from pathlib import Path

import config

# Setup logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def is_container_running(client: docker.DockerClient, name: str) -> bool:
    """Check if a Docker container is running."""
    try:
        container = client.containers.get(name)
        return container.status == 'running'
    except docker.errors.NotFound:
        return False
    except Exception as e:
        logger.error(f"Error checking container {name}: {e}")
        return False


def start_qdrant(client: docker.DockerClient):
    """Start Qdrant container if not running."""
    if not is_container_running(client, config.DOCKER_QDRANT_CONTAINER):
        logger.info("Starting Qdrant container...")
        try:
            client.containers.run(
                config.DOCKER_QDRANT_IMAGE,
                name=config.DOCKER_QDRANT_CONTAINER,
                ports={'6333/tcp': config.QDRANT_PORT, '6334/tcp': 6334},
                volumes={
                    str(config.DATA_DIR.resolve()): {'bind': '/qdrant/storage', 'mode': 'rw'},
                },
                detach=True,
                restart_policy={"Name": "unless-stopped"}
            )
            logger.info(f"Qdrant container started: {config.DOCKER_QDRANT_CONTAINER}")
        except Exception as e:
            logger.error(f"Failed to start Qdrant container: {e}")
            raise
    else:
        logger.info(f"Qdrant container already running: {config.DOCKER_QDRANT_CONTAINER}")


def start_ollama(client: docker.DockerClient):
    """Start Ollama-MedCPT container if not running."""
    if not is_container_running(client, config.DOCKER_OLLAMA_CONTAINER):
        logger.info("Starting Ollama-MedCPT container...")
        try:
            client.containers.run(
                config.DOCKER_OLLAMA_IMAGE,
                name=config.DOCKER_OLLAMA_CONTAINER,
                ports={'11434/tcp': 11434},
                detach=True,
                restart_policy={"Name": "unless-stopped"}
            )
            logger.info(f"Ollama container started: {config.DOCKER_OLLAMA_CONTAINER}")
        except Exception as e:
            logger.error(f"Failed to start Ollama container: {e}")
            raise
    else:
        logger.info(f"Ollama container already running: {config.DOCKER_OLLAMA_CONTAINER}")


def main():
    """Main entry point for service management."""
    try:
        logger.info("Checking Docker services...")

        # Initialize Docker client
        client = docker.from_env()

        # Verify Docker is accessible
        client.ping()
        logger.info("Docker daemon is accessible")

        # Start services
        start_qdrant(client)
        start_ollama(client)

        logger.info("All services are running")

    except docker.errors.DockerException as e:
        logger.error(f"Docker error: {e}")
        logger.error("Please ensure Docker is installed and running")
        raise
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise


if __name__ == "__main__":
    main()
