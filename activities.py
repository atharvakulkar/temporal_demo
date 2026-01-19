"""
activities.py

All activities for the Referral Intake demo Temporal workflow.

Notes:
- These are async functions that simulate external calls with asyncio.sleep.
- They write JSON outputs to the local ./data directory for visibility.
- No real APIs or credentials are used.
- Each activity is decorated with @activity.defn so the Temporal SDK can register them.
"""

import asyncio
import json
import logging
import os
import random
import uuid
from datetime import datetime
from typing import Dict, Any, List

# Temporal activity decorator
from temporalio import activity

LOG = logging.getLogger("activities")
LOG.setLevel(logging.INFO)
if not LOG.handlers:
    ch = logging.StreamHandler()
    ch.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    LOG.addHandler(ch)

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
os.makedirs(DATA_DIR, exist_ok=True)


@activity.defn
async def fetch_allscripts_data(referral_id: str) -> Dict[str, Any]:
    """
    Simulate fetching a referral from Allscripts and write to data/allscripts_referral_<id>.json
    """
    LOG.info("fetch_allscripts_data.start referral_id=%s", referral_id)
    await asyncio.sleep(1.5)  # simulate network / processing delay

    # Mock patient referral data
    referral = {
        "referral_id": referral_id,
        "fetched_at": datetime.utcnow().isoformat() + "Z",
        "patient": {
            "first_name": "John",
            "last_name": "Doe",
            "dob": "1945-09-12",
            "age": 80,
            "gender": "M",
            "patient_id": f"PAT-{random.randint(1000,9999)}",
        },
        "diagnosis": "End-stage congestive heart failure",
        "referring_physician": {
            "name": "Dr. Alice Smith",
            "npi": "1234567890"
        },
        "notes": "Referred for hospice evaluation."
    }

    path = os.path.join(DATA_DIR, f"allscripts_referral_{referral_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(referral, f, indent=2)

    LOG.info("fetch_allscripts_data.wrote path=%s", path)
    return referral


@activity.defn
async def receive_external_document(referral_id: str) -> Dict[str, Any]:
    """
    Simulate receiving an external document (e.g., PDF converted to text).
    Stores the document as JSON under data/external_document_<id>.json
    """
    LOG.info("receive_external_document.start referral_id=%s", referral_id)
    await asyncio.sleep(1.0)  # simulate delay

    # Mock unstructured clinical document text
    doc_text = (
        "Patient: John Doe\n"
        "DOB: 1945-09-12\n"
        "Diagnosis: CHF, progressive dyspnea, weight loss\n"
        "Insurance: Medicare\n"
        "Referring MD: Dr. Alice Smith\n"
        "Notes: Patient has declining functional status and frequent hospitalizations."
    )

    doc = {
        "referral_id": referral_id,
        "received_at": datetime.utcnow().isoformat() + "Z",
        "format": "text",
        "content": doc_text,
    }

    path = os.path.join(DATA_DIR, f"external_document_{referral_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=2)

    LOG.info("receive_external_document.wrote path=%s", path)
    return doc


@activity.defn
async def analyze_document(document: Dict[str, Any]) -> Dict[str, Any]:
    """
    Simulate NLP extraction of key fields from document content.
    Writes structured JSON to data/analysis_output_<id>.json
    """
    LOG.info("analyze_document.start referral_id=%s", document.get("referral_id"))
    await asyncio.sleep(2.0)  # simulate NLP processing delay

    text = document.get("content", "")

    # Very simple deterministic "NLP" extraction using string parsing (mock)
    def extract_field(prefix: str) -> str:
        for line in text.splitlines():
            if line.startswith(prefix):
                return line.split(":", 1)[1].strip()
        return ""

    extracted = {
        "referral_id": document.get("referral_id"),
        "patient_name": extract_field("Patient") or "John Doe",
        "dob": extract_field("DOB") or "1945-09-12",
        "diagnosis": extract_field("Diagnosis") or "Unknown",
        "insurance": extract_field("Insurance") or "Unknown",
        "physician": extract_field("Referring MD") or "Unknown",
        "raw_text_length": len(text),
        "analyzed_at": datetime.utcnow().isoformat() + "Z",
        "confidence": round(random.uniform(0.7, 0.99), 2),  # mock confidence
    }

    path = os.path.join(DATA_DIR, f"analysis_output_{extracted['referral_id']}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(extracted, f, indent=2)

    LOG.info("analyze_document.wrote path=%s extracted=%s", path, {"patient_name": extracted["patient_name"], "diagnosis": extracted["diagnosis"]})
    return extracted


@activity.defn
async def evaluate_policy(analysis: Dict[str, Any]) -> Dict[str, Any]:
    """
    Simple mock eligibility rules engine.
    Returns status: APPROVED / REJECTED / REVIEW_REQUIRED
    """
    LOG.info("evaluate_policy.start referral_id=%s", analysis.get("referral_id"))
    await asyncio.sleep(0.7)  # simulate rules engine time

    diagnosis = analysis.get("diagnosis", "").lower()
    age = None
    # In real world age would come from patient DOB; use mocked value sometimes:
    try:
        # If allscripts file is present, read age
        allscripts_path = os.path.join(DATA_DIR, f"allscripts_referral_{analysis.get('referral_id')}.json")
        if os.path.exists(allscripts_path):
            with open(allscripts_path, "r", encoding="utf-8") as f:
                allscripts = json.load(f)
            age = allscripts.get("patient", {}).get("age")
    except Exception:
        age = None

    # Mock policy logic:
    if "terminal" in diagnosis or "end-stage" in diagnosis or (age is not None and age >= 85):
        status = "APPROVED"
        reason = "Meets hospice clinical criteria"
    elif "unknown" in diagnosis or analysis.get("confidence", 0) < 0.75:
        status = "REVIEW_REQUIRED"
        reason = "Low confidence or unclear diagnosis"
    else:
        # For demo: random reject to show workflow paths
        if random.random() < 0.15:
            status = "REJECTED"
            reason = "Insurance coverage not verified (mock)"
        else:
            status = "APPROVED"
            reason = "Policy rules satisfied"

    result = {
        "referral_id": analysis.get("referral_id"),
        "policy_status": status,
        "policy_reason": reason,
        "evaluated_at": datetime.utcnow().isoformat() + "Z",
    }

    LOG.info("evaluate_policy.result %s", result)
    return result


@activity.defn
async def acceptance_decision(policy_result: Dict[str, Any], analysis: Dict[str, Any]) -> Dict[str, Any]:
    """
    Decide final intake acceptance (Yes/No) based on policy_result.
    """
    LOG.info("acceptance_decision.start referral_id=%s", policy_result.get("referral_id"))
    await asyncio.sleep(0.5)

    status = policy_result.get("policy_status")
    if status == "APPROVED":
        decision = "ACCEPT"
        note = "Accepted based on policy"
    elif status == "REVIEW_REQUIRED":
        # For demo assume some manual review required -> set to PENDING
        decision = "PENDING_REVIEW"
        note = "Manual review required"
    else:
        decision = "DECLINE"
        note = "Declined by policy"

    result = {
        "referral_id": policy_result.get("referral_id"),
        "decision": decision,
        "note": note,
        "decision_at": datetime.utcnow().isoformat() + "Z",
    }

    LOG.info("acceptance_decision.result %s", result)
    return result


@activity.defn
async def ai_analyzer(analysis: Dict[str, Any]) -> Dict[str, Any]:
    """
    Mock AI check for missing or incomplete fields.
    Returns one of:
    - READY_FOR_REVIEW
    - CRITICAL_INFORMATION_MISSING
    - PARTIAL_INFORMATION
    """
    LOG.info("ai_analyzer.start referral_id=%s", analysis.get("referral_id"))
    await asyncio.sleep(1.0)

    missing = []
    for field in ("patient_name", "dob", "diagnosis", "insurance", "physician"):
        if not analysis.get(field):
            missing.append(field)

    if len(missing) == 0 and analysis.get("confidence", 0) >= 0.8:
        status = "READY_FOR_REVIEW"
        detail = "All core fields present"
    elif len(missing) >= 2:
        status = "CRITICAL_INFORMATION_MISSING"
        detail = f"Missing fields: {missing}"
    else:
        status = "PARTIAL_INFORMATION"
        detail = f"Missing/low confidence on: {missing}"

    result = {
        "referral_id": analysis.get("referral_id"),
        "ai_status": status,
        "ai_detail": detail,
        "checked_at": datetime.utcnow().isoformat() + "Z",
        "missing_fields": missing,
    }

    LOG.info("ai_analyzer.result %s", result)
    return result


@activity.defn
async def send_magic_link(referral_id: str, contact: str = "patient@example.com") -> Dict[str, Any]:
    """
    Simulate generating a magic link and "sending" via email/SMS (logged).
    Also simulate whether user clicked the link.
    """
    LOG.info("send_magic_link.start referral_id=%s contact=%s", referral_id, contact)
    await asyncio.sleep(0.4)

    link_token = str(uuid.uuid4())
    magic_link = f"https://demo.hospice.app/magic/{link_token}"

    # Simulate sending (we only log)
    send_record = {
        "referral_id": referral_id,
        "to": contact,
        "magic_link": magic_link,
        "sent_at": datetime.utcnow().isoformat() + "Z",
    }
    LOG.info("send_magic_link.sent %s", send_record)

    # Simulate user action with a random small delay
    await asyncio.sleep(0.5)
    clicked = random.random() < 0.5
    action = "clicked" if clicked else "pending"

    result = {
        **send_record,
        "user_action": action,
        "action_at": datetime.utcnow().isoformat() + "Z" if clicked else None,
    }

    LOG.info("send_magic_link.result %s", {"referral_id": referral_id, "user_action": action})
    return result


@activity.defn
async def list_pending_referrals(count: int = 3) -> List[str]:
    """
    Simulate searching for pending referrals to process and return a list of referral IDs.
    This is the 'search' behavior requested and is mocked for demo purposes.
    """
    LOG.info("list_pending_referrals.start count=%d", count)
    await asyncio.sleep(0.6)

    referrals = [f"REF-{uuid.uuid4().hex[:8]}" for _ in range(count)]

    # Write a simple file for visibility
    path = os.path.join(DATA_DIR, f"pending_referrals_{int(datetime.utcnow().timestamp())}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"generated_at": datetime.utcnow().isoformat() + "Z", "referrals": referrals}, f, indent=2)

    LOG.info("list_pending_referrals.wrote path=%s referrals=%s", path, referrals)
    return referrals