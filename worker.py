# worker.py
"""
Start a Temporal worker to host ReferralIntakeWorkflow, ReferralIntakeParentWorkflow, and activities.

Run: python worker.py
"""

import asyncio
import logging
import sys
from temporalio.client import Client
from temporalio.worker import Worker

from workflow import ReferralIntakeWorkflow
from parent_workflow import ReferralIntakeParentWorkflow
import activities  # register activity functions from module

LOG = logging.getLogger("worker")
LOG.setLevel(logging.INFO)
if not LOG.handlers:
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    LOG.addHandler(ch)


async def run_worker():
    # Connect to local Temporal server (Docker quickstart default port)
    client = await Client.connect("localhost:7233")
    LOG.info("Connected to Temporal at localhost:7233")

    # Register workflow(s) and activity callables
    worker = Worker(
        client,
        task_queue="referral-intake-task-queue",
        workflows=[ReferralIntakeWorkflow, ReferralIntakeParentWorkflow],
        activities=[
            activities.fetch_allscripts_data,
            activities.receive_external_document,
            activities.analyze_document,
            activities.evaluate_policy,
            activities.acceptance_decision,
            activities.ai_analyzer,
            activities.send_magic_link,
            activities.list_pending_referrals,  # new search activity
        ],
    )
    LOG.info("Worker started on task queue: referral-intake-task-queue (press Ctrl+C to exit)")
    await worker.run()

if __name__ == "__main__":
    try:
        asyncio.run(run_worker())
    except KeyboardInterrupt:
        LOG.info("Worker stopped by user")