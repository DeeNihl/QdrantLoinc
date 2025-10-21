"""
Generate LOINC documentation chunks from CSV data.

Converts LOINC CSV data into structured markdown documents with 10 semantic blocks.
"""
import csv
import logging
from pathlib import Path

import config

# Setup logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def generate_loinc_docs(input_csv: Path = None, output_dir: Path = None):
    """
    Generate LOINC documentation chunks from CSV.

    Args:
        input_csv: Path to input CSV file (defaults to config.INPUT_DIR/loinc_sample.csv)
        output_dir: Output directory for markdown files (defaults to config.INPUT_DIR)
    """
    if input_csv is None:
        input_csv = config.INPUT_DIR / 'loinc_sample.csv'

    if output_dir is None:
        output_dir = config.INPUT_DIR

    # Ensure paths are Path objects
    input_csv = Path(input_csv)
    output_dir = Path(output_dir)

    # Create output directory if it doesn't exist
    output_dir.mkdir(parents=True, exist_ok=True)

    if not input_csv.exists():
        logger.error(f"Input CSV not found: {input_csv}")
        raise FileNotFoundError(f"Input CSV not found: {input_csv}")

    logger.info(f"Processing CSV: {input_csv}")
    logger.info(f"Output directory: {output_dir}")

    processed_count = 0

    try:
        with open(input_csv, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row_num, row in enumerate(reader, start=1):
                try:
                    # Skip if row doesn't have enough columns
                    if len(row) < 13:
                        logger.warning(f"Row {row_num}: Insufficient columns ({len(row)}). Skipping.")
                        continue

                    loinc_num = row[0]
                    component = row[1]
                    prop = row[2]
                    time_aspct = row[3]
                    system = row[4]
                    scale_typ = row[5]
                    method_typ = row[6]
                    klass = row[7]
                    long_common_name = row[9]
                    short_name = row[10]
                    external_copyright_notice = row[11]
                    status = row[12]

                    content = f"""# LOINC Code: {loinc_num}

## Block 1: Primary Code Identification
LOINC Code: {loinc_num}
Long Common Name: {long_common_name}
Short Name: {short_name}
Display Name: {long_common_name}
Status: {status}

## Block 2: Clinical Terminology and Classification
Component: {component}
Property: {prop}
Time Aspect: {time_aspct}
System: {system}
Scale Type: {scale_typ}
Method Type: {method_typ}
Class: {klass}

## Block 3: Technical Definition and Measurement
Definition: {long_common_name}
Measurement Type: {prop}
Units:
Normal Range:
Calculation:

## Block 4: Clinical Context and Applications
Clinical Use:
Associated Conditions:
Clinical Significance:
Diagnostic Applications:
Panel Associations:

## Block 5: Related Laboratory Tests
Panel Members:
Related LOINC Codes:
Commonly Ordered With:
Workflow Relationships:

## Block 6: Synonyms and Alternative Names
Synonyms:
Abbreviations:
Legacy Terms:
International Variants:
Common Names:

## Block 7: Specimen and Collection Information
Specimen Type: {system}
Collection Method:
Container:
Stability:
Special Instructions:

## Block 8: Quality and Standardization
Method Standardization:
Quality Control:
Analytical Variables:
Precision:
Interference:

## Block 9: Regulatory and Administrative
Copyright: {external_copyright_notice}
Version Information:
Usage Rights:
Mapping Standards:
System Integration:

## Block 10: Cross-References and External Mappings
SNOMED CT:
ICD Codes:
CPT Codes:
UCUM Units:
External IDs:
"""
                    output_file = output_dir / f"{loinc_num}.loinc-chunk.md"
                    with open(output_file, "w", encoding='utf-8') as out_file:
                        out_file.write(content)

                    processed_count += 1
                    logger.debug(f"Generated: {output_file}")

                except Exception as e:
                    logger.error(f"Error processing row {row_num}: {e}")
                    continue

        logger.info(f"Successfully generated {processed_count} LOINC documentation files")

    except Exception as e:
        logger.error(f"Fatal error during document generation: {e}")
        raise


def main():
    """Main entry point for document generation."""
    try:
        logger.info("Starting LOINC document generation")
        generate_loinc_docs()
        logger.info("Document generation completed successfully")
    except Exception as e:
        logger.error(f"Document generation failed: {e}")
        raise


if __name__ == "__main__":
    main()
