"""Nightly refresh (APScheduler). Import kept lazy so unit tests need no scheduler dep."""
from __future__ import annotations


def start_nightly_refresh(members, adapter, store, hour: int = 1, minute: int = 30):
    from apscheduler.schedulers.background import BackgroundScheduler

    from app.data.ingestion import refresh_universe

    sched = BackgroundScheduler(timezone="Asia/Kolkata")
    sched.add_job(lambda: refresh_universe(members, adapter, store),
                  "cron", hour=hour, minute=minute, id="eeip-nightly-refresh")
    sched.start()
    return sched
