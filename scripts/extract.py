import sys                                  # command-line arguments
from pathlib import Path

from app.ingestion.loader import load_document
from app.ingestion.models import DocumentError


def main() -> None:
    if len(sys.argv) != 2:                  # [0] is the script, [1] the file
        sys.exit("Usage: python -m scripts.extract <file>")
    path = Path(sys.argv[1])
    if not path.is_file():
        sys.exit(f"File not found: {path}")
    try:
        document = load_document(path.name, path.read_bytes())
    except DocumentError as error:
        sys.exit(f"Error: {error}")         # friendly message, no traceback

    print(f"File: {document.filename} ({document.file_type})")
    print(f"Sections: {len(document.sections)}")
    for section in document.sections:
        print(f"\n[{section.location}]")
        print(section.text[:200])           # preview only


if __name__ == "__main__":                  # run only when executed directly
    main()