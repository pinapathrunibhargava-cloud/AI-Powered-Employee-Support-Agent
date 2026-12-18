import json
from pathlib import Path
import re
import uuid

from core.config import get_settings


class StoragePaths:
    """Resolved directories for original uploads and processed extraction artifacts."""

    def __init__(self, base_dir: Path | str | None = None) -> None:
        configured = base_dir if base_dir is not None else get_settings().kb_storage_dir
        self.root = Path(configured).resolve()
        self.original_dir = self.root / 'documents' / 'original'
        self.extracted_dir = self.root / 'processed' / 'extracted'

    def ensure_directories(self) -> None:
        self.original_dir.mkdir(parents=True, exist_ok=True)
        self.extracted_dir.mkdir(parents=True, exist_ok=True)


def sanitize_original_filename(raw_filename: str | None) -> str:
    """Strip directory components and unsafe characters while keeping display readability."""
    if not raw_filename:
        return 'document'
    basename = Path(raw_filename.replace('\\', '/')).name.strip()
    if not basename or basename in {'.', '..'}:
        return 'document'

    path_obj = Path(basename)
    stem = re.sub(r'[^A-Za-z0-9._-]+', '_', path_obj.stem).strip('._-') or 'document'
    suffix = re.sub(r'[^A-Za-z0-9.]+', '', path_obj.suffix.lower())
    max_stem_len = max(1, 200 - len(suffix))
    return f'{stem[:max_stem_len]}{suffix}'


def build_unique_storage_filename(document_id: str, extension: str) -> str:
    """Generate a collision-free internal filename containing zero user input."""
    clean_ext = extension.lower() if extension.startswith('.') else f'.{extension.lower()}'
    return f'{document_id}_{uuid.uuid4().hex[:12]}{clean_ext}'


def build_extracted_filename(document_id: str) -> str:
    """Generate an internal filename for persisted extracted text metadata."""
    return f'{document_id}.json'


def safe_resolve(base_dir: Path, filename: str) -> Path:
    """Resolve a filename inside base_dir, blocking path traversal."""
    if not filename or '/' in filename or '\\' in filename or '..' in filename:
        raise ValueError('Invalid internal storage filename.')
    resolved_base = base_dir.resolve()
    target = (resolved_base / filename).resolve()
    if not target.is_relative_to(resolved_base):
        raise ValueError('Resolved storage path escapes storage root.')
    return target


def save_original_file(
    document_id: str,
    extension: str,
    content: bytes,
    storage_dir: Path | str | None = None,
) -> str:
    """Persist raw uploaded bytes to the original documents directory."""
    paths = StoragePaths(storage_dir)
    paths.ensure_directories()
    storage_filename = build_unique_storage_filename(document_id, extension)
    target = safe_resolve(paths.original_dir, storage_filename)
    target.write_bytes(content)
    return storage_filename


def read_original_file(
    storage_filename: str,
    storage_dir: Path | str | None = None,
) -> bytes:
    """Read raw bytes of an uploaded document from persistent storage."""
    paths = StoragePaths(storage_dir)
    target = safe_resolve(paths.original_dir, storage_filename)
    if not target.is_file():
        raise FileNotFoundError(
            f'Stored original document file is missing: {storage_filename}'
        )
    return target.read_bytes()


def save_extracted_artifact(
    document_id: str,
    payload: dict,
    storage_dir: Path | str | None = None,
) -> str:
    """Persist cleaned extracted text and page boundaries as JSON for Phase 4B reuse."""
    paths = StoragePaths(storage_dir)
    paths.ensure_directories()
    extracted_filename = build_extracted_filename(document_id)
    target = safe_resolve(paths.extracted_dir, extracted_filename)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    return extracted_filename


def has_extracted_artifact(
    extracted_filename: str | None,
    storage_dir: Path | str | None = None,
) -> bool:
    """Return whether the extracted text artifact exists on disk."""
    if not extracted_filename:
        return False
    paths = StoragePaths(storage_dir)
    try:
        target = safe_resolve(paths.extracted_dir, extracted_filename)
    except ValueError:
        return False
    return target.is_file()


def delete_document_files(
    storage_filename: str | None,
    extracted_filename: str | None,
    storage_dir: Path | str | None = None,
) -> None:
    """Remove stored original and extracted files safely."""
    paths = StoragePaths(storage_dir)
    if storage_filename:
        try:
            safe_resolve(paths.original_dir, storage_filename).unlink(missing_ok=True)
        except ValueError:
            pass
    if extracted_filename:
        try:
            safe_resolve(paths.extracted_dir, extracted_filename).unlink(missing_ok=True)
        except ValueError:
            pass
