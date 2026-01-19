# parent_workflow.py
"""
ReferralIntakeParentWorkflow

Parent workflow that finds pending referrals and starts child workflows for each in parallel.
"""

from typing import List, Dict, Any
import logging
from datetime import timedelta
from temporalio import workflow
from temporalio.common import RetryPolicy

# Import child workflow and activity
from workflow import ReferralIntakeWorkflow
from activities import list_pending_referrals

LOG = logging.getLogger("parent_workflow")
LOG.setLevel(logging.INFO)
if not LOG.handlers:
    import sys
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    LOG.addHandler(ch)


@workflow.defn
class ReferralIntakeParentWorkflow:
    @workflow.run
    async def run(self, referrals_count: int = 3) -> Dict[str, Any]:
        LOG.info("ReferralIntakeParentWorkflow.start count=%d", referrals_count)

        activity_kwargs = {
            "start_to_close_timeout": timedelta(seconds=20),
            "retry_policy": RetryPolicy(initial_interval=timedelta(seconds=1), maximum_attempts=2),
        }

        # 1) Search / list referrals (mock activity)
        referrals: List[str] = await workflow.execute_activity(list_pending_referrals, referrals_count, **activity_kwargs)
        LOG.info("ReferralIntakeParentWorkflow.found %d referrals", len(referrals))

        # 2) Start child workflows in parallel
        handles = []
        for rid in referrals:
            child_id = f"child-referral-{rid}"
            handle = workflow.start_child_workflow(
                ReferralIntakeWorkflow.run,
                rid,
                id=child_id,
                task_queue="referral-intake-task-queue",
            )
            LOG.info("ReferralIntakeParentWorkflow.started_child referral_id=%s child_id=%s", rid, child_id)
            handles.append((rid, handle))

        # 3) Wait for children and aggregate
        results = {}
        for rid, handle in handles:
            try:
                child_result = await handle.result()
                results[rid] = {"status": "COMPLETED", "result": child_result}
                LOG.info("ReferralIntakeParentWorkflow.child_completed referral_id=%s", rid)
            except Exception as e:
                results[rid] = {"status": "FAILED", "error": str(e)}
                LOG.error("ReferralIntakeParentWorkflow.child_failed referral_id=%s error=%s", rid, e)

        summary = {
            "parent_run_id": workflow.info().run_id,
            "processed_at": workflow.now().isoformat(),
            "referral_count": len(referrals),
            "results": results,
        }

        LOG.info("ReferralIntakeParentWorkflow.complete processed=%d", len(referrals))
        return summary