import re

import frappe

# Workshop result -> Interview status
STATUS_MAP = {
    "passed the test": "Cleared",
    "failed the test": "Rejected",
}


def _digits(value):
    return re.sub(r"\D", "", value or "")


def _same_phone(a, b):
    a, b = _digits(a), _digits(b)
    # compare the last 9 digits so +971 / 00971 / 0 prefixes don't matter
    return len(a) >= 9 and len(b) >= 9 and a[-9:] == b[-9:]


def _find_trial_report(applicant):
    """Return the latest unlinked, submitted Trial Workshop Interview with the same phone number."""
    applicant_phone = applicant.get("phone_number")
    if not applicant_phone:
        return None

    reports = frappe.get_all(
        "Trial Workshop Interview",
        filters={"docstatus": 1, "job_applicant": ["is", "not set"]},
        fields=[
            "name", "mob_no", "designation", "date",
            "status", "interview_evaluation_report",
        ],
        order_by="date desc, creation desc",
    )

    for r in reports:
        if _same_phone(applicant_phone, r.mob_no):
            return r
    return None


def link_trial_workshop_interview(doc, method=None):
    """Job Applicant on_update: match a trial report by phone number and create the Trial Interview."""
    try:
        report = _find_trial_report(doc)
        if not report:
            return

        # No duplicate Interview for the same applicant and round
        if frappe.db.exists(
            "Interview",
            {"job_applicant": doc.name, "interview_round": "Trial", "docstatus": ["!=", 2]},
        ):
            return

        status = STATUS_MAP.get((report.status or "").strip().lower(), "Pending")

        interview = frappe.get_doc({
            "doctype": "Interview",
            "interview_round": "Trial",
            "job_applicant": doc.name,
            "job_opening": doc.job_title,
            "designation": doc.designation or report.designation,
            "scheduled_on": report.date,
            "from_time": "09:00:00",
            "to_time": "10:00:00",
            "status": status,
            "custom_interviewer_category": "Workshop",
            "custom_interview_evaluation_report": report.interview_evaluation_report,
            "custom_staff_category": doc.get("custom_staff_category") or "Non Office Staff",
        })
        interview.insert(ignore_permissions=True)

        # Submitted doc: write the link directly to the database
        frappe.db.set_value(
            "Trial Workshop Interview", report.name, "job_applicant", doc.name,
            update_modified=False,
        )

        frappe.msgprint(
            f"Trial Interview {interview.name} was created from Trial Workshop report {report.name}.",
            alert=True,
        )

    except Exception:
        # Never block HR from creating the applicant
        frappe.log_error(
            title="Trial Workshop Interview auto-link failed",
            message=frappe.get_traceback(),
        )