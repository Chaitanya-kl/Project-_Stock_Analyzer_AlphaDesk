"""Pre/post-market scheduled jobs. Limitation (documented, not hidden): this skips
weekends only -- it does NOT know the NSE trading holiday calendar, so it will
attempt to run (harmlessly, just against stale/closed-market data) on exchange
holidays that fall on a weekday. A proper holiday calendar is a good follow-up, not
a blocker for local use.
"""

from __future__ import annotations

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.db.base import SessionLocal
from app.ledger_outcomes import update_ledger_outcomes
from app.llm.factory import get_llm_provider
from app.orchestrator import ChiefStrategist

logger = logging.getLogger(__name__)

IST = "Asia/Kolkata"

_scheduler: BackgroundScheduler | None = None


def _run_pre_market() -> None:
    logger.info("Pre-market job starting")
    db = SessionLocal()
    try:
        llm = get_llm_provider()
        ChiefStrategist(db=db, llm=llm).run_full_analysis()
    except RuntimeError as exc:
        logger.warning("Pre-market job skipped: %s", exc)
    except Exception:  # noqa: BLE001
        logger.exception("Pre-market job failed")
    finally:
        db.close()


def _run_post_market() -> None:
    logger.info("Post-market job starting")
    db = SessionLocal()
    try:
        update_ledger_outcomes(db)
        llm = get_llm_provider()
        ChiefStrategist(db=db, llm=llm).run_full_analysis()
    except RuntimeError as exc:
        logger.warning("Post-market job skipped: %s", exc)
    except Exception:  # noqa: BLE001
        logger.exception("Post-market job failed")
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler:
    global _scheduler
    if _scheduler is not None:
        return _scheduler

    scheduler = BackgroundScheduler(timezone=IST)
    scheduler.add_job(
        _run_pre_market, CronTrigger(day_of_week="mon-fri", hour=9, minute=0, timezone=IST), id="pre_market"
    )
    scheduler.add_job(
        _run_post_market, CronTrigger(day_of_week="mon-fri", hour=15, minute=45, timezone=IST), id="post_market"
    )
    scheduler.start()
    _scheduler = scheduler
    return scheduler


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
