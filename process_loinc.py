"""
Process LOINC data and store embeddings in Qdrant vector database.

This module reads LOINC CSV files, generates embeddings using Ollama,
and stores them in Qdrant with error recovery and checkpointing.
"""
import csv
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional
import ollama
from qdrant_client import QdrantClient, models

import config

# Setup logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(config.LOG_FILE),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class LoincProcessor:
    """Process LOINC data with error recovery and checkpointing."""

    def __init__(self):
        """Initialize clients and load checkpoint if exists."""
        self.ollama_client = ollama.Client(host=config.OLLAMA_HOST)
        self.qdrant_client = QdrantClient(host=config.QDRANT_HOST, port=config.QDRANT_PORT)
        self.checkpoint_file = config.CHECKPOINT_DIR / "loinc_processing.json"
        self.last_processed_id = self.load_checkpoint()
        self.part_lookup = None

    def load_checkpoint(self) -> int:
        """Load the last processed record ID from checkpoint."""
        if self.checkpoint_file.exists():
            try:
                with open(self.checkpoint_file, 'r') as f:
                    data = json.load(f)
                    last_id = data.get('last_processed_id', 0)
                    logger.info(f"Resuming from checkpoint: {last_id}")
                    return last_id
            except Exception as e:
                logger.warning(f"Could not load checkpoint: {e}. Starting from beginning.")
                return 0
        return 0

    def save_checkpoint(self, record_id: int):
        """Save current progress to checkpoint file."""
        try:
            with open(self.checkpoint_file, 'w') as f:
                json.dump({
                    'last_processed_id': record_id,
                    'collection': config.QDRANT_COLLECTION_NAME
                }, f)
            logger.debug(f"Checkpoint saved at record {record_id}")
        except Exception as e:
            logger.error(f"Failed to save checkpoint: {e}")

    def get_embedding(self, text: str) -> Optional[List[float]]:
        """Generate embedding for text with retry logic."""
        for attempt in range(config.MAX_RETRIES):
            try:
                response = self.ollama_client.embed(
                    model=config.OLLAMA_MODEL,
                    input=text
                )
                return response["embedding"]
            except Exception as e:
                logger.warning(f"Embedding attempt {attempt + 1} failed: {e}")
                if attempt < config.MAX_RETRIES - 1:
                    import time
                    time.sleep(config.RETRY_DELAY * (2 ** attempt))  # Exponential backoff
                else:
                    logger.error(f"Failed to generate embedding after {config.MAX_RETRIES} attempts")
                    return None

    def create_part_lookup(self) -> Dict[str, str]:
        """Create lookup table for LOINC part names."""
        if not config.PART_CSV_PATH.exists():
            logger.warning(f"Part CSV not found at {config.PART_CSV_PATH}. Using raw values.")
            return {}

        part_lookup = {}
        try:
            with open(config.PART_CSV_PATH, 'r', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    part_lookup[row['PartNumber']] = row['PartName']
            logger.info(f"Loaded {len(part_lookup)} part definitions")
        except Exception as e:
            logger.error(f"Failed to load part lookup: {e}")
        return part_lookup

    def create_collection(self):
        """Create or recreate Qdrant collection."""
        try:
            # Check if collection exists
            collections = self.qdrant_client.get_collections().collections
            collection_exists = any(c.name == config.QDRANT_COLLECTION_NAME for c in collections)

            if collection_exists and self.last_processed_id > 0:
                logger.info(f"Collection '{config.QDRANT_COLLECTION_NAME}' exists. Resuming...")
            else:
                self.qdrant_client.recreate_collection(
                    collection_name=config.QDRANT_COLLECTION_NAME,
                    vectors_config=models.VectorParams(
                        size=config.EMBEDDING_DIM,
                        distance=models.Distance.COSINE
                    ),
                )
                logger.info(f"Collection '{config.QDRANT_COLLECTION_NAME}' created")
                self.last_processed_id = 0  # Reset if recreating
        except Exception as e:
            logger.error(f"Could not create collection: {e}")
            raise

    def process_csv(self):
        """Process LOINC CSV and store embeddings in Qdrant."""
        if not config.LOINC_CSV_PATH.exists():
            logger.error(f"LOINC CSV not found at {config.LOINC_CSV_PATH}")
            raise FileNotFoundError(f"LOINC CSV not found: {config.LOINC_CSV_PATH}")

        logger.info(f"Processing LOINC CSV: {config.LOINC_CSV_PATH}")

        # Load part lookup
        self.part_lookup = self.create_part_lookup()

        # Create collection
        self.create_collection()

        # Process CSV
        points = []
        processed_count = 0
        skipped_count = 0
        error_count = 0

        try:
            with open(config.LOINC_CSV_PATH, 'r', encoding='utf-8') as csvfile:
                reader = csv.DictReader(csvfile)

                for i, row in enumerate(reader, start=1):
                    # Skip already processed records
                    if i <= self.last_processed_id:
                        skipped_count += 1
                        continue

                    try:
                        # Validate required fields
                        required_fields = ['LOINC_NUM', 'LONG_COMMON_NAME', 'COMPONENT',
                                         'PROPERTY', 'TIME_ASPCT', 'SYSTEM', 'SCALE_TYP',
                                         'METHOD_TYP', 'CLASS']

                        missing_fields = [f for f in required_fields if not row.get(f)]
                        if missing_fields:
                            logger.warning(f"Row {i}: Missing fields {missing_fields}. Skipping.")
                            error_count += 1
                            continue

                        # Get full names from part lookup
                        component = row['COMPONENT']
                        prop = self.part_lookup.get(row['PROPERTY'], row['PROPERTY'])
                        time_aspct = self.part_lookup.get(row['TIME_ASPCT'], row['TIME_ASPCT'])
                        system = self.part_lookup.get(row['SYSTEM'], row['SYSTEM'])
                        scale_typ = self.part_lookup.get(row['SCALE_TYP'], row['SCALE_TYP'])
                        method_typ = self.part_lookup.get(row['METHOD_TYP'], row['METHOD_TYP'])

                        # Construct descriptive text
                        text_to_embed = (
                            f"This LOINC term is for '{row['LONG_COMMON_NAME']}'. "
                            f"Component: {component}. Property: {prop}. "
                            f"Time Aspect: {time_aspct}. System: {system}. "
                            f"Scale: {scale_typ}. Method: {method_typ}. "
                            f"Class: {row['CLASS']}."
                        )

                        # Generate embedding
                        embedding = self.get_embedding(text_to_embed)
                        if embedding is None:
                            logger.error(f"Row {i}: Failed to generate embedding. Skipping.")
                            error_count += 1
                            continue

                        # Prepare payload
                        payload = {
                            "Fully-Specified Name": row['LONG_COMMON_NAME'],
                            "LOINC code": row['LOINC_NUM'],
                            "Component": component,
                            "Property": prop,
                            "Time": time_aspct,
                            "System": system,
                            "Scale": scale_typ,
                            "Method": method_typ,
                        }

                        # Create point for Qdrant
                        points.append(models.PointStruct(
                            id=i,
                            vector=embedding,
                            payload=payload
                        ))

                        processed_count += 1

                        # Upsert in batches
                        if len(points) >= config.BATCH_SIZE:
                            self._upsert_batch(points)
                            points = []

                        # Save checkpoint periodically
                        if processed_count % config.CHECKPOINT_INTERVAL == 0:
                            self.save_checkpoint(i)
                            logger.info(f"Progress: {processed_count} records processed, {error_count} errors")

                    except Exception as e:
                        logger.error(f"Error processing row {i}: {e}")
                        error_count += 1
                        continue

                # Upsert any remaining points
                if points:
                    self._upsert_batch(points)

                # Final checkpoint
                self.save_checkpoint(i)

        except Exception as e:
            logger.error(f"Fatal error during CSV processing: {e}")
            raise

        logger.info("=" * 60)
        logger.info("Processing Complete")
        logger.info(f"Total processed: {processed_count}")
        logger.info(f"Skipped (already processed): {skipped_count}")
        logger.info(f"Errors: {error_count}")
        logger.info("=" * 60)

    def _upsert_batch(self, points: List[models.PointStruct]):
        """Upsert a batch of points to Qdrant with retry logic."""
        for attempt in range(config.MAX_RETRIES):
            try:
                self.qdrant_client.upsert(
                    collection_name=config.QDRANT_COLLECTION_NAME,
                    wait=True,
                    points=points
                )
                logger.info(f"Upserted batch of {len(points)} points")
                return
            except Exception as e:
                logger.warning(f"Upsert attempt {attempt + 1} failed: {e}")
                if attempt < config.MAX_RETRIES - 1:
                    import time
                    time.sleep(config.RETRY_DELAY * (2 ** attempt))
                else:
                    logger.error(f"Failed to upsert batch after {config.MAX_RETRIES} attempts")
                    raise


def main():
    """Main entry point for LOINC processing."""
    try:
        logger.info("Starting LOINC processing")
        config.print_config()

        processor = LoincProcessor()
        processor.process_csv()

        logger.info("LOINC processing completed successfully")
    except Exception as e:
        logger.error(f"LOINC processing failed: {e}")
        raise


if __name__ == "__main__":
    main()
