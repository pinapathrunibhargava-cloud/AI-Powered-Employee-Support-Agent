import argparse
import logging
import time

from sqlalchemy import text

from core.config import get_settings
from db.session import SessionLocal, engine
from db.seed import seed_initial_data

logger = logging.getLogger(__name__)


def wait_for_database(max_attempts: int = 30, delay_seconds: float = 2.0) -> None:
    """Wait until the configured database accepts connections."""
    for attempt in range(1, max_attempts + 1):
        try:
            with engine.connect() as conn:
                conn.execute(text('SELECT 1'))
            return
        except Exception as exc:
            logger.warning(
                'Database not ready (attempt %s/%s): %s',
                attempt,
                max_attempts,
                exc,
            )
            if attempt == max_attempts:
                raise
            time.sleep(delay_seconds)


def run_seed() -> dict[str, int]:
    settings = get_settings()
    if not settings.seed_demo_data:
        return {'skipped': 1}
    with SessionLocal() as db:
        return seed_initial_data(db)


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    parser = argparse.ArgumentParser(description='Database readiness & idempotent seed.')
    parser.add_argument(
        '--wait-only',
        action='store_true',
        help='Only wait for database connectivity without running seed.',
    )
    args = parser.parse_args()

    wait_for_database()
    if not args.wait_only:
        result = run_seed()
        logger.info('Idempotent database seed completed: %s', result)
