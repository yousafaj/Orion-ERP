import frappe
from frappe.utils import get_url_to_form, formatdate

DOCTYPE = "Interview"


def notify_interviewers_on_schedule(doc, method=None):
    """
    Notify the interviewers (system notification + email) that an interview
    has been scheduled. Sent only once per Interview.
    """

    if doc.doctype != DOCTYPE:
        return

    # Already notified once -> never again
    if doc.get("custom_interviewer_notified"):
        return

    # Only when the scheduled date is set
    if not doc.scheduled_on:
        return

    if doc.get("status") == "Cancelled":
        return

    interviewers = {
        row.interviewer
        for row in (doc.get("interview_details") or [])
        if row.get("interviewer")
    }

    if not interviewers:
        return

    applicant_name = (
        frappe.db.get_value("Job Applicant", doc.job_applicant, "applicant_name")
        or doc.job_applicant
    )

    scheduled_date = formatdate(doc.scheduled_on)

    subject = f"Interview Scheduled - {applicant_name} on {scheduled_date}"
    message = (
        f"An interview for job applicant {applicant_name} "
        f"is scheduled on {scheduled_date}."
    )

    document_url = get_url_to_form(DOCTYPE, doc.name)

    email_message = f"""
        <p>Hello,</p>

        <p>{frappe.utils.escape_html(message)}</p>

        <p>
            <b>Interview:</b> {frappe.utils.escape_html(doc.name)}<br>
            <b>Candidate:</b> {frappe.utils.escape_html(applicant_name or "")}<br>
            <b>Designation:</b> {frappe.utils.escape_html(doc.designation or "")}<br>
            <b>Interview Round:</b> {frappe.utils.escape_html(doc.interview_round or "")}<br>
            <b>Scheduled On:</b> {frappe.utils.escape_html(scheduled_date)}
        </p>

        <p><a href="{document_url}">Open Interview</a></p>

        <p>Thank you.</p>
    """

    sent_to_anyone = False

    for user in interviewers:

        enabled = frappe.db.get_value("User", user, "enabled")
        if not enabled:
            continue

        # 1. System notification
        try:
            frappe.get_doc({
                "doctype": "Notification Log",
                "for_user": user,
                "from_user": frappe.session.user,
                "type": "Alert",
                "document_type": DOCTYPE,
                "document_name": doc.name,
                "subject": subject,
                "email_content": message,
            }).insert(ignore_permissions=True)
            sent_to_anyone = True

        except Exception:
            frappe.log_error(
                frappe.get_traceback(),
                "Interview System Notification Error"
            )

        # 2. Email
        user_email = frappe.db.get_value("User", user, "email") or user

        try:
            frappe.sendmail(
                recipients=[user_email],
                subject=subject,
                message=email_message,
                reference_doctype=DOCTYPE,
                reference_name=doc.name,
                now=True,
            )
            sent_to_anyone = True

        except Exception:
            frappe.log_error(
                frappe.get_traceback(),
                "Interview Email Notification Error"
            )

    # Mark as notified so it is never sent again
    if sent_to_anyone:
        doc.db_set("custom_interviewer_notified", 1, update_modified=False)