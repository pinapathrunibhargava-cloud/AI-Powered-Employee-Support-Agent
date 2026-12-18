"""CLI runner for Stage 3 RAG Evaluation (offline-only by default).

Never modifies production MySQL, production ChromaDB, .env files, or sample KB files,
and never calls Groq APIs unless an explicit external evaluation harness is supplied.
"""

from __future__ import annotations

import argparse
import gc
from pathlib import Path
import sys
import tempfile

THIS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = THIS_DIR.parents[2]
BACKEND_ROOT = PROJECT_ROOT / 'application' / 'backend'
for p in (str(THIS_DIR), str(BACKEND_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from evaluator import (  # noqa: E402
    DEFAULT_DATASET_PATH,
    DEFAULT_SAMPLE_DOCS_DIR,
    build_temp_sample_vector_store,
    load_cached_local_embedder,
    load_rag_dataset,
    run_rag_evaluation,
    write_evaluation_reports,
)

DEFAULT_REPORT_MD = (
    PROJECT_ROOT / 'qa-automation' / 'reports' / 'rag-evaluation-report.md'
)
DEFAULT_REPORT_JSON = (
    PROJECT_ROOT / 'qa-automation' / 'reports' / 'rag-evaluation-results.json'
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description='Run Stage 3 offline RAG retrieval and citation evaluation.'
    )
    parser.add_argument(
        '--mode',
        choices=('auto', 'sample-local'),
        default='auto',
        help='sample-local requires cached local SentenceTransformer weights without network access.',
    )
    parser.add_argument('--dataset', type=Path, default=DEFAULT_DATASET_PATH)
    parser.add_argument('--sample-dir', type=Path, default=DEFAULT_SAMPLE_DOCS_DIR)
    parser.add_argument('--report-md', type=Path, default=DEFAULT_REPORT_MD)
    parser.add_argument('--report-json', type=Path, default=DEFAULT_REPORT_JSON)
    args = parser.parse_args()

    known_sources = {
        p.name for p in args.sample_dir.iterdir() if p.is_file()
    }
    cases = load_rag_dataset(args.dataset, known_source_documents=known_sources)

    embedder = load_cached_local_embedder()
    if embedder is None:
        raise RuntimeError(
            'Cached sentence-transformers/all-MiniLM-L6-v2 weights were not found locally; '
            'no network download was attempted per offline QA rules.'
        )

    execution_label = (
        'Executed using actual indexed sample documents in isolated temporary ChromaDB '
        '(cached all-MiniLM-L6-v2, no Groq LLM calls)'
    )
    with tempfile.TemporaryDirectory(
        prefix='rag_eval_chroma_', ignore_cleanup_errors=True
    ) as tmp_dir:
        store, chunk_counts = build_temp_sample_vector_store(
            sample_dir=args.sample_dir,
            persist_dir=Path(tmp_dir),
            collection_name='qa_stage3_sample_eval',
            embedding_service=embedder,
        )
        report = run_rag_evaluation(
            cases=cases,
            embedding_service=embedder,
            vector_store=store,
            dataset_path=args.dataset,
            execution_label=execution_label,
            answer_generator=None,
        )
        write_evaluation_reports(
            report=report,
            md_path=args.report_md,
            json_path=args.report_json,
            indexed_chunk_counts=chunk_counts,
        )
        store._client = None
        gc.collect()

    print(
        f'RAG evaluation complete ({report.total_cases} cases): '
        f'Precision@{report.top_k}={report.mean_precision_at_k:.4f}, '
        f'Recall@{report.top_k}={report.mean_recall_at_k:.4f}, '
        f'MRR={report.mean_reciprocal_rank:.4f}, '
        f'HitRate@{report.top_k}={report.hit_rate_at_k:.4f}, '
        f'CitationMatchRate={report.citation_filename_match_rate:.4f}'
    )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
