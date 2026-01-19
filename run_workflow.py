"""
run_workflow.py

Quick script to start a workflow execution from a local client.

Run: python run_workflow.py
"""
import asyncio
import logging
import uuid
from temporalio.client import Client
from workflow import ReferralIntakeWorkflow

LOG = logging.getLogger("run_workflow")
LOG.setLevel(logging.INFO)
if not LOG.handlers:
    import sys
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    LOG.addHandler(ch)


async def main():
    client = await Client.connect("localhost:7233")
    LOG.info("Connected to Temporal at localhost:7233")

    referral_id = f"REF-{uuid.uuid4().hex[:8]}"
    LOG.info("Starting ReferralIntakeWorkflow for referral_id=%s", referral_id)

    # Start workflow execution (detached)
    handle = await client.start_workflow(
        ReferralIntakeWorkflow.run,
        referral_id,
        id=f"referral-workflow-{referral_id}",
        task_queue="referral-intake-task-queue",
    )

    LOG.info("Started workflow id=%s run_id=%s", handle.id, handle.run_id)
    LOG.info("You can observe the workflow in Temporal Web UI at http://localhost:8088")

    # Optionally wait for completion and print result (demo-friendly)
    result = await handle.result()
    LOG.info("Workflow completed. Summary:\n%s", result)


if __name__ == "__main__":
    asyncio.run(main())