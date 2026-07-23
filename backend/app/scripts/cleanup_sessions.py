import argparse
import sys
import time
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, or_, select

from app.db.session import SessionLocal
from app.models.entities import UserSession
from app.security.sessions import delete_expired_sessions


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Clean expired and old revoked database sessions.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only report matching sessions without deleting them.",
    )
    parser.add_argument(
        "--revoked-retention-days",
        type=int,
        default=7,
        help="Keep revoked sessions for this many days before deleting them.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    started = time.monotonic()
    now = datetime.now(UTC)
    revoked_before = now - timedelta(days=args.revoked_retention_days)

    try:
        with SessionLocal() as db:
            predicate = or_(
                UserSession.expires_at < now,
                UserSession.revoked_at.is_not(None) & (UserSession.revoked_at < revoked_before),
            )
            scanned = db.scalar(select(func.count()).select_from(UserSession).where(predicate)) or 0
            deleted = (
                0 if args.dry_run else delete_expired_sessions(db, revoked_before=revoked_before)
            )
    except Exception as exc:
        print(f"session cleanup failed: {exc.__class__.__name__}", file=sys.stderr)
        return 1

    elapsed_ms = int((time.monotonic() - started) * 1000)
    mode = "dry-run" if args.dry_run else "delete"
    print(f"mode={mode} scanned={scanned} deleted={deleted} elapsed_ms={elapsed_ms}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
