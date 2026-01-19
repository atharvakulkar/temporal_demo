"""
workflow.py

Defines ReferralIntakeWorkflow for the Hospice Referral Intake demo.
"""

import logging
from datetime import timedelta
from temporalio import workflow
from temporalio.common import RetryPolicy

# Import activities (these are registered by the worker)
from activities import (
    fetch_allscripts_data,
    receive_external_document,
    analyze_document,
    evaluate_policy,
    acceptance_decision,
    ai_analyzer,
    send_magic_link,
)

LOG = logging.getLogger("workflow")
LOG.setLevel(logging.INFO)
if not LOG.handlers:
    import sys
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    LOG.addHandler(ch)


@workflow.defn
class ReferralIntakeWorkflow:
    """
    Main workflow for referral intake orchestration.
    """

    @workflow.run
    async def run(self, referral_id: str) -> dict:
        LOG.info("ReferralIntakeWorkflow.start referral_id=%s", referral_id)

        # Activity options using SDK-compatible names
        activity_kwargs = {
            "start_to_close_timeout": timedelta(seconds=30),
            "retry_policy": RetryPolicy(initial_interval=timedelta(seconds=1), maximum_attempts=3),
        }

        # 1. Fetch Referral Data from Allscripts (Mock)
        allscripts = await workflow.execute_activity(fetch_allscripts_data, referral_id, **activity_kwargs)
        LOG.info("workflow.fetched_allscript referral_id=%s patient=%s", referral_id, allscripts.get("patient", {}).get("patient_id"))

        # 2. External Document Intake
        external_doc = await workflow.execute_activity(receive_external_document, referral_id, **activity_kwargs)
        LOG.info("workflow.external_document_received referral_id=%s length=%d", referral_id, external_doc.get("raw_text_length", len(external_doc.get("content", ""))))

        # 3. Document Analyzer
        analysis = await workflow.execute_activity(analyze_document, external_doc, **activity_kwargs)
        LOG.info("workflow.analysis_result referral_id=%s diagnosis=%s", referral_id, analysis.get("diagnosis"))

        # 4. Policy Evaluation
        policy_result = await workflow.execute_activity(evaluate_policy, analysis, **activity_kwargs)
        LOG.info("workflow.policy_result referral_id=%s status=%s", referral_id, policy_result.get("policy_status"))

        # 5. Acceptance Criteria
        acceptance = await workflow.execute_activity(acceptance_decision, policy_result, analysis, **activity_kwargs)
        LOG.info("workflow.acceptance_decision referral_id=%s decision=%s", referral_id, acceptance.get("decision"))

        # 6. AI Analyzer
        ai_result = await workflow.execute_activity(ai_analyzer, analysis, **activity_kwargs)
        LOG.info("workflow.ai_result referral_id=%s status=%s", referral_id, ai_result.get("ai_status"))

        # 7. Magic Link Notification
        contact = analysis.get("patient_name", "patient") + " <patient@example.com>"
        magic = await workflow.execute_activity(send_magic_link, referral_id, contact, **activity_kwargs)
        LOG.info("workflow.magic_link_sent referral_id=%s user_action=%s", referral_id, magic.get("user_action"))

        summary = {
            "referral_id": referral_id,
            "policy": policy_result,
            "acceptance": acceptance,
            "ai_check": ai_result,
            "magic_link": {"to": magic.get("to"), "user_action": magic.get("user_action")},
            "analysis_summary": {"patient_name": analysis.get("patient_name"), "diagnosis": analysis.get("diagnosis")},
        }

        LOG.info("ReferralIntakeWorkflow.complete referral_id=%s decision=%s", referral_id, acceptance.get("decision"))
        return summary