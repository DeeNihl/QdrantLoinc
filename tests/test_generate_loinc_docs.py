"""
Tests for LOINC documentation generation.
"""
import pytest
from pathlib import Path
from unittest.mock import patch
import generate_loinc_docs


def test_generate_loinc_docs_success(sample_loinc_csv, test_data_dir):
    """Test successful document generation."""
    output_dir = test_data_dir / 'output'
    output_dir.mkdir(parents=True, exist_ok=True)

    generate_loinc_docs.generate_loinc_docs(
        input_csv=sample_loinc_csv,
        output_dir=output_dir
    )

    # Check that markdown files were created
    markdown_files = list(output_dir.glob("*.loinc-chunk.md"))
    assert len(markdown_files) > 0

    # Verify file content
    first_file = markdown_files[0]
    content = first_file.read_text()

    assert "LOINC Code:" in content
    assert "Block 1: Primary Code Identification" in content
    assert "Block 10: Cross-References and External Mappings" in content


def test_generate_loinc_docs_default_paths(sample_loinc_csv, test_data_dir):
    """Test document generation with default paths."""
    input_dir = test_data_dir / 'input'
    input_dir.mkdir(parents=True, exist_ok=True)

    # Copy sample CSV to input dir with expected name
    sample_csv_in_input = input_dir / 'loinc_sample.csv'
    sample_csv_in_input.write_text(sample_loinc_csv.read_text())

    with patch('config.INPUT_DIR', input_dir):
        generate_loinc_docs.generate_loinc_docs()

        # Check that files were created in input dir
        markdown_files = list(input_dir.glob("*.loinc-chunk.md"))
        assert len(markdown_files) > 0


def test_generate_loinc_docs_missing_input(test_data_dir):
    """Test document generation with missing input file."""
    nonexistent = test_data_dir / 'nonexistent.csv'

    with pytest.raises(FileNotFoundError):
        generate_loinc_docs.generate_loinc_docs(input_csv=nonexistent)


def test_generate_loinc_docs_creates_output_dir(sample_loinc_csv, test_data_dir):
    """Test that output directory is created if it doesn't exist."""
    output_dir = test_data_dir / 'new_output_dir'
    assert not output_dir.exists()

    generate_loinc_docs.generate_loinc_docs(
        input_csv=sample_loinc_csv,
        output_dir=output_dir
    )

    assert output_dir.exists()


def test_generate_loinc_docs_handles_insufficient_columns(test_data_dir):
    """Test handling of rows with insufficient columns."""
    # Create CSV with incomplete row
    csv_content = """LOINC_NUM,COMPONENT
10001-1,Glucose
"""
    csv_file = test_data_dir / 'incomplete.csv'
    csv_file.write_text(csv_content)

    output_dir = test_data_dir / 'output'

    # Should not raise exception, just skip invalid rows
    generate_loinc_docs.generate_loinc_docs(
        input_csv=csv_file,
        output_dir=output_dir
    )


def test_generate_loinc_docs_file_content_structure(sample_loinc_csv, test_data_dir):
    """Test that generated files have correct structure."""
    output_dir = test_data_dir / 'output'

    generate_loinc_docs.generate_loinc_docs(
        input_csv=sample_loinc_csv,
        output_dir=output_dir
    )

    markdown_files = list(output_dir.glob("*.loinc-chunk.md"))
    assert len(markdown_files) > 0

    content = markdown_files[0].read_text()

    # Verify all 10 blocks are present
    for i in range(1, 11):
        assert f"Block {i}:" in content

    # Verify key fields
    assert "Long Common Name:" in content
    assert "Component:" in content
    assert "Property:" in content


def test_main_function(sample_loinc_csv, test_data_dir):
    """Test main entry point."""
    input_dir = test_data_dir / 'input'
    input_dir.mkdir(parents=True, exist_ok=True)

    sample_csv_in_input = input_dir / 'loinc_sample.csv'
    sample_csv_in_input.write_text(sample_loinc_csv.read_text())

    with patch('config.INPUT_DIR', input_dir):
        # Should not raise any exceptions
        generate_loinc_docs.main()
