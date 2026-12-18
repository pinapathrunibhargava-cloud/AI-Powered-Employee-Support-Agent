from dataclasses import dataclass
import io
from pathlib import Path
import re
import zipfile

from docx import Document as DocxDocument
from pypdf import PdfReader

from services.storage_service import sanitize_original_filename

SUPPORTED_EXTENSIONS = {'.pdf', '.docx', '.txt', '.md'}


class DocumentValidationError(Exception):
    """Raised when an uploaded file fails extension, size, or magic-content checks."""


class DocumentProcessingError(Exception):
    """Raised when text extraction or chunking fails on a stored document."""


@dataclass(frozen=True)
class ExtractedPage:
    page_number: int | None
    text: str


@dataclass(frozen=True)
class ExtractionResult:
    normalized_text: str
    pages: list[ExtractedPage]
    page_count: int | None


@dataclass(frozen=True)
class TextChunkData:
    chunk_index: int
    content: str
    char_count: int
    page_start: int | None
    page_end: int | None


def validate_upload_payload(
    raw_filename: str | None,
    content: bytes,
    max_size_bytes: int,
) -> tuple[str, str]:
    """Validate extension, non-empty size, size ceiling, and basic file signature."""
    sanitized_name = sanitize_original_filename(raw_filename)
    extension = Path(sanitized_name).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise DocumentValidationError(
            'Unsupported file format. Allowed formats: PDF (.pdf), Word (.docx), Text (.txt), Markdown (.md).'
        )

    if len(content) == 0:
        raise DocumentValidationError('Uploaded file is empty.')

    if len(content) > max_size_bytes:
        max_mb = max(1, max_size_bytes // (1024 * 1024))
        raise DocumentValidationError(
            f'File exceeds maximum allowed size of {max_mb} MB.'
        )

    _validate_content_signature(extension, content)
    return sanitized_name, extension


def _validate_content_signature(extension: str, content: bytes) -> None:
    if extension == '.pdf':
        if b'%PDF-' not in content[:1024]:
            raise DocumentValidationError(
                'File content does not match a valid PDF document header.'
            )
    elif extension == '.docx':
        if not content.startswith((b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08')):
            raise DocumentValidationError(
                'File content does not match a valid DOCX archive.'
            )
    elif extension in {'.txt', '.md'}:
        if b'\x00' in content[:4096]:
            raise DocumentValidationError(
                'Binary content is not allowed in plain text or Markdown files.'
            )


def normalize_text(raw_text: str) -> str:
    """Normalize line endings and excessive whitespace while preserving headings and paragraphs."""
    text = raw_text.replace('\r\n', '\n').replace('\r', '\n')
    lines = [re.sub(r'[ \t]+', ' ', line).rstrip() for line in text.split('\n')]
    cleaned = '\n'.join(lines)
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
    return cleaned.strip()


def extract_document_text(extension: str, content: bytes) -> ExtractionResult:
    """Dispatch text extraction based on validated file extension."""
    ext = extension.lower()
    if ext == '.pdf':
        return _extract_pdf(content)
    if ext == '.docx':
        return _extract_docx(content)
    if ext in {'.txt', '.md'}:
        return _extract_plain_text(content)
    raise DocumentProcessingError(f'Unsupported file extension for extraction: {ext}')


def _extract_pdf(content: bytes) -> ExtractionResult:
    try:
        reader = PdfReader(io.BytesIO(content))
    except Exception as exc:
        raise DocumentProcessingError(
            f'Unable to read PDF document structure: {exc}'
        ) from exc

    if reader.is_encrypted:
        try:
            decrypt_status = reader.decrypt('')
            if decrypt_status == 0:
                raise DocumentProcessingError(
                    'Password-protected PDFs cannot be processed.'
                )
        except DocumentProcessingError:
            raise
        except Exception as exc:
            raise DocumentProcessingError(
                'Password-protected PDFs cannot be processed.'
            ) from exc

    total_pages = len(reader.pages)
    if total_pages == 0:
        raise DocumentProcessingError('The PDF document contains zero pages.')

    extracted_pages: list[ExtractedPage] = []
    for page_idx, page in enumerate(reader.pages, start=1):
        try:
            raw_page_text = page.extract_text() or ''
        except Exception as exc:
            raise DocumentProcessingError(
                f'Failed to extract text from PDF page {page_idx}: {exc}'
            ) from exc

        cleaned = normalize_text(raw_page_text)
        if cleaned:
            extracted_pages.append(ExtractedPage(page_number=page_idx, text=cleaned))

    if not extracted_pages:
        raise DocumentProcessingError(
            'This PDF contains no extractable text. Scanned PDFs require OCR, '
            'which is not supported in the current implementation.'
        )

    combined = '\n\n'.join(page.text for page in extracted_pages)
    return ExtractionResult(
        normalized_text=combined,
        pages=extracted_pages,
        page_count=total_pages,
    )


def _extract_docx(content: bytes) -> ExtractionResult:
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            if 'word/document.xml' not in zf.namelist():
                raise DocumentProcessingError(
                    'The uploaded file is not a valid Word (.docx) document.'
                )
        doc = DocxDocument(io.BytesIO(content))
    except DocumentProcessingError:
        raise
    except Exception as exc:
        raise DocumentProcessingError(
            f'Unable to read DOCX document content: {exc}'
        ) from exc

    blocks: list[str] = []
    for paragraph in doc.paragraphs:
        cleaned = normalize_text(paragraph.text)
        if cleaned:
            blocks.append(cleaned)

    for table in doc.tables:
        for row in table.rows:
            row_cells = [
                normalize_text(cell.text)
                for cell in row.cells
                if normalize_text(cell.text)
            ]
            if row_cells:
                blocks.append(' | '.join(row_cells))

    combined = normalize_text('\n\n'.join(blocks))
    if not combined:
        raise DocumentProcessingError(
            'The DOCX document contains no extractable text.'
        )

    return ExtractionResult(
        normalized_text=combined,
        pages=[ExtractedPage(page_number=None, text=combined)],
        page_count=None,
    )


def _extract_plain_text(content: bytes) -> ExtractionResult:
    decoded: str | None = None
    for encoding in ('utf-8-sig', 'utf-8', 'cp1252', 'latin-1'):
        try:
            decoded = content.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    if decoded is None:
        raise DocumentProcessingError(
            'Unable to decode text document with UTF-8 or Latin-1 encodings.'
        )

    cleaned = normalize_text(decoded)
    if not cleaned:
        raise DocumentProcessingError(
            'The uploaded file contains no readable text content.'
        )

    return ExtractionResult(
        normalized_text=cleaned,
        pages=[ExtractedPage(page_number=None, text=cleaned)],
        page_count=None,
    )


def _split_long_block(text: str, max_chars: int) -> list[str]:
    """Split an oversized paragraph into individual sentences or bounded slices."""
    if len(text) <= max_chars:
        return [text]

    sentences = [
        part.strip()
        for part in re.split(r'(?<=[.!?])\s+|\n+', text)
        if part and part.strip()
    ]
    if len(sentences) <= 1:
        # Unbroken long token/sentence: bounded slicing at word boundaries when possible.
        parts: list[str] = []
        cursor = 0
        length = len(text)
        while cursor < length:
            end = min(cursor + max_chars, length)
            if end < length:
                space_idx = text.rfind(' ', cursor + max_chars // 2, end)
                if space_idx > cursor:
                    end = space_idx
            piece = text[cursor:end].strip()
            if piece:
                parts.append(piece)
            cursor = end if end > cursor else cursor + max_chars
        return parts

    result: list[str] = []
    for sentence in sentences:
        if len(sentence) > max_chars:
            result.extend(_split_long_block(sentence, max_chars))
        else:
            result.append(sentence)
    return result


def _build_segments(
    pages: list[ExtractedPage], max_chars: int, overlap_chars: int
) -> list[tuple[str, int | None]]:
    split_threshold = max(1, max_chars - overlap_chars)
    segments: list[tuple[str, int | None]] = []
    for page in pages:
        paragraphs = [
            para.strip() for para in page.text.split('\n\n') if para.strip()
        ]
        for para in paragraphs:
            if len(para) <= split_threshold:
                segments.append((para, page.page_number))
            else:
                for piece in _split_long_block(para, split_threshold):
                    segments.append((piece, page.page_number))
    return segments


def _select_overlap_tail(
    chunk_segments: list[tuple[str, int | None]],
    overlap_chars: int,
) -> list[tuple[str, int | None]]:
    """Select trailing segments (or trimmed tail segment) up to overlap_chars."""
    if overlap_chars <= 0 or not chunk_segments:
        return []

    selected: list[tuple[str, int | None]] = []
    total = 0
    for seg_text, page_num in reversed(chunk_segments):
        if len(seg_text) <= overlap_chars and (
            total == 0 or total + len(seg_text) + 2 <= overlap_chars
        ):
            selected.append((seg_text, page_num))
            total += len(seg_text) + (2 if total > 0 else 0)
            if total >= overlap_chars:
                break
        elif total == 0:
            # Trim tail of a longer segment on a word boundary to honor overlap budget.
            tail = seg_text[-overlap_chars:]
            first_space = tail.find(' ')
            if 0 < first_space < len(tail) - 1:
                tail = tail[first_space + 1 :].strip()
            if tail:
                selected.append((tail, page_num))
            break
        else:
            break

    selected.reverse()
    return selected


def chunk_extraction(
    extraction: ExtractionResult,
    chunk_size: int = 1000,
    chunk_overlap: int = 150,
) -> list[TextChunkData]:
    """Deterministically split extracted text into overlapping, page-aware chunks."""
    if chunk_size <= 0:
        raise DocumentProcessingError('chunk_size must be a positive integer.')
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise DocumentProcessingError(
            'chunk_overlap must be >= 0 and smaller than chunk_size.'
        )

    segments = _build_segments(extraction.pages, chunk_size, chunk_overlap)
    if not segments:
        raise DocumentProcessingError('No text segments available for chunking.')

    chunks: list[TextChunkData] = []
    current_segments: list[tuple[str, int | None]] = []
    current_len = 0

    for seg_text, page_num in segments:
        sep_len = 2 if current_segments else 0
        if current_len + sep_len + len(seg_text) <= chunk_size:
            current_segments.append((seg_text, page_num))
            current_len += sep_len + len(seg_text)
            continue

        if current_segments:
            chunks.append(_finalize_chunk(len(chunks), current_segments))
            overlap_segments = _select_overlap_tail(current_segments, chunk_overlap)
            # Ensure progress even if overlap + new segment exceeds chunk_size.
            overlap_len = sum(len(t) for t, _ in overlap_segments) + max(
                0, (len(overlap_segments) - 1) * 2
            )
            while (
                overlap_segments
                and overlap_len + 2 + len(seg_text) > chunk_size
            ):
                removed_text, _ = overlap_segments.pop(0)
                overlap_len = sum(len(t) for t, _ in overlap_segments) + max(
                    0, (len(overlap_segments) - 1) * 2
                )
                if not overlap_segments:
                    break
            current_segments = overlap_segments
            current_len = overlap_len

        sep_len = 2 if current_segments else 0
        current_segments.append((seg_text, page_num))
        current_len += sep_len + len(seg_text)

    if current_segments:
        # Avoid emitting a trailing duplicate chunk that only repeats overlap text.
        joined_tail = '\n\n'.join(text for text, _ in current_segments)
        if not chunks or chunks[-1].content != joined_tail:
            chunks.append(_finalize_chunk(len(chunks), current_segments))

    return chunks


def _finalize_chunk(
    chunk_index: int,
    segments: list[tuple[str, int | None]],
) -> TextChunkData:
    content = '\n\n'.join(text for text, _ in segments).strip()
    page_numbers = [p for _, p in segments if p is not None]
    page_start = min(page_numbers) if page_numbers else None
    page_end = max(page_numbers) if page_numbers else None
    return TextChunkData(
        chunk_index=chunk_index,
        content=content,
        char_count=len(content),
        page_start=page_start,
        page_end=page_end,
    )
