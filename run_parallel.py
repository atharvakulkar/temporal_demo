# run_parallel.py
"""
run_parallel.py

Starts the ReferralIntakeParentWorkflow which finds mock pending referrals and spawns child workflows to
process them in parallel.

Run: python run_parallel.py
"""
import asyncio
import logging
import sys
from temporalio.client import Client
from parent_workflow import ReferralIntakeParentWorkflow

LOG = logging.getLogger("run_parallel")
LOG.setLevel(logging.INFO)
if not LOG.handlers:
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    LOG.addHandler(ch)


async def main():
    client = await Client.connect("localhost:7233")
    LOG.info("Connected to Temporal at localhost:7233")

    # Request number of mock referrals to process in parallel
    referrals_count = 4
    LOG.info("Starting ReferralIntakeParentWorkflow to process %d referrals", referrals_count)

    handle = await client.start_workflow(
        ReferralIntakeParentWorkflow.run,
        referrals_count,
        id=f"parent-referral-run-{referrals_count}-{int(asyncio.get_event_loop().time())}",
        task_queue="referral-intake-task-queue",
    )

    LOG.info("Started parent workflow id=%s run_id=%s", handle.id, handle.run_id)
    LOG.info("Observe the workflow and spawned children in Temporal Web UI at http://localhost:8088")

    result = await handle.result()
    LOG.info("Parent workflow completed. Summary:\n%s", result)


if __name__ == "__main__":
    asyncio.run(main())