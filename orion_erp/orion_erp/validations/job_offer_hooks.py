
# import frappe
# from frappe import _
# from frappe.utils import get_url_to_form, getdate, today, flt

# DOCTYPE = "Job Offer"

# # Workflow states
# DRAFT = "Draft"
# PENDING_HR = "Pending HR Approval"
# PENDING_DEPARTMENT = "Pending Department Approval"
# AWAITING_HR_ACCEPTANCE = "Awaiting HR Acceptance"
# PENDING_HR_REVERIFICATION = "Pending HR Re-Verification"
# PENDING_GM = "Pending GM Approval"
# APPROVED = "Approved"
# REJECTED = "Rejected"

# # Roles notified when the Job Offer is fully approved (visa processing can start).
# # Add "HR Manager" here if HR Managers should also receive it.
# APPROVED_NOTIFY_ROLES = ("General Manager", "HR User")

# CERT_TABLE = "custom_certificates"
# CERT_NAME_FIELD = "certification_name"   # change to your child table's real fieldnames
# CERT_ATTACH_FIELD = "attachment"         # must be an Attach field
# PASSPORT_CERT = "Passport"               # must exist in Employee Certificate

# # Interview round -> row title in the certificates table.
# # Every title here must exist in Employee Certificate (if certification_name is a Link).
# INTERVIEW_ROUND_CERTS = {
#     "Adnoc Medical": "Adnoc Medical Report",
#     "Direct Interview - Fleet Coordinator": "Interview Evaluation Report",
# }


# def get_users_with_role(role):
#     return frappe.get_all(
#         "Has Role",
#         filters={"role": role, "parenttype": "User"},
#         pluck="parent",
#     )


# def get_workflow_recipients(doc, state):
#     """
#     Return the users who should receive notification
#     for the newly entered workflow state.
#     """

#     users = []

#     # HR Manager approval
#     if state == PENDING_HR:
#         users = get_users_with_role("HR Manager")

#     # Selected Department Manager
#     elif state == PENDING_DEPARTMENT:
#         manager = doc.custom_department_manager
#         if manager:
#             users = [manager]

#     # General Manager approval
#     elif state == PENDING_GM:
#         users = get_users_with_role("General Manager")

#     # HR User acceptance
#     elif state == AWAITING_HR_ACCEPTANCE:
#         users = get_users_with_role("HR User")

#     # HR Manager re-verification
#     elif state == PENDING_HR_REVERIFICATION:
#         users = get_users_with_role("HR Manager")

#     # Final approval: notify GM and HR users to start visa processing
#     elif state == APPROVED:
#         for role in APPROVED_NOTIFY_ROLES:
#             users += get_users_with_role(role)

#     # Rejected: notify the creator
#     elif state == REJECTED:
#         if doc.owner:
#             users = [doc.owner]

#     # Remove duplicates, disabled users and Administrator
#     recipients = []

#     for user in set(users):

#         if not user or user == "Administrator":
#             continue

#         enabled = frappe.db.get_value("User", user, "enabled")

#         if enabled:
#             recipients.append(user)

#     return recipients


# def send_job_offer_notification(doc, user, state):
#     """
#     Send both system notification and email.
#     """

#     state_messages = {
#         PENDING_HR: "A Job Offer requires your HR approval.",
#         PENDING_DEPARTMENT: "A Job Offer requires your Department approval.",
#         PENDING_GM: "A Job Offer requires your approval.",
#         AWAITING_HR_ACCEPTANCE: "A Job Offer is waiting for HR acceptance.",
#         PENDING_HR_REVERIFICATION: "A Job Offer requires HR re-verification.",
#         APPROVED: (
#             "The Job Offer approval process is complete. "
#             "You can now start the visa processing for this employee."
#         ),
#         REJECTED: "The Job Offer has been rejected.",
#     }

#     message = state_messages.get(state)

#     if not message:
#         return

#     user_email = frappe.db.get_value("User", user, "email")

#     if state == APPROVED:
#         subject = f"Job Offer Approved - Start Visa Processing ({doc.name})"
#     else:
#         subject = f"Job Offer Workflow - {state}"

#     document_url = get_url_to_form(DOCTYPE, doc.name)

#     email_message = f"""
#         <p>Hello,</p>

#         <p>{message}</p>

#         <p>
#             <b>Job Offer:</b> {frappe.utils.escape_html(doc.name)}<br>
#             <b>Candidate:</b> {frappe.utils.escape_html(doc.applicant_name or "")}<br>
#             <b>Department:</b> {frappe.utils.escape_html(doc.custom_department or "")}<br>
#             <b>Staff Category:</b> {frappe.utils.escape_html(doc.custom_staff_category or "")}<br>
#             <b>Current Stage:</b> {frappe.utils.escape_html(state)}
#         </p>

#         <p>
#             <a href="{document_url}">Open Job Offer</a>
#         </p>

#         <p>Thank you.</p>
#     """

#     # 1. Create system notification
#     try:
#         notification = frappe.get_doc({
#             "doctype": "Notification Log",
#             "for_user": user,
#             "from_user": frappe.session.user,
#             "type": "Alert",
#             "document_type": DOCTYPE,
#             "document_name": doc.name,
#             "subject": subject,
#             "email_content": message,
#         })

#         notification.insert(ignore_permissions=True)

#     except Exception:
#         frappe.log_error(
#             frappe.get_traceback(),
#             "Job Offer System Notification Error"
#         )

#     # 2. Send email separately
#     if user_email:

#         try:
#             frappe.sendmail(
#                 recipients=[user_email],
#                 subject=subject,
#                 message=email_message,
#                 reference_doctype=DOCTYPE,
#                 reference_name=doc.name,
#                 now=True,
#             )

#         except Exception:
#             frappe.log_error(
#                 frappe.get_traceback(),
#                 "Job Offer Email Notification Error"
#             )


# def notify_job_offer_workflow_change(doc, method=None):
#     """
#     Send notifications only when workflow state changes.
#     """

#     if doc.doctype != DOCTYPE:
#         return

#     old_doc = doc.get_doc_before_save()

#     if not old_doc:
#         return

#     old_state = old_doc.get("workflow_state")
#     new_state = doc.get("workflow_state")

#     # Do not send notifications for normal field updates.
#     if old_state == new_state:
#         return

#     recipients = get_workflow_recipients(doc, new_state)

#     for user in recipients:
#         send_job_offer_notification(doc, user, new_state)


# def job_offer_on_update(doc, method=None):

#     # System and email notifications
#     notify_job_offer_workflow_change(doc, method)


# def validate_job_offer_workflow(doc, method=None):
#     """Validate Job Offer rejection and record the rejecting user."""

#     if doc.doctype != DOCTYPE:
#         return

#     old_doc = doc.get_doc_before_save()

#     if not old_doc:
#         return

#     old_state = old_doc.get("workflow_state")
#     new_state = doc.get("workflow_state")

#     # When the Job Offer is rejected
#     if new_state == REJECTED and old_state != REJECTED:

#         # Rejection reason is mandatory
#         if not doc.custom_rejection_reason:
#             frappe.throw(
#                 _("Please enter the Rejection Reason before rejecting this Job Offer.")
#             )

#         # Automatically record the logged-in user
#         doc.custom_rejected_by = frappe.session.user


# def fetch_interview_reports(doc, method=None):
#     # only touch drafts / new docs
#     if not doc.job_applicant or doc.docstatus != 0:
#         return

#     existing = {row.get(CERT_ATTACH_FIELD) for row in doc.get(CERT_TABLE) or []}

#     def add_row(title, url):

#         if not url or url in existing:
#         #     return

#         # if not frappe.db.exists("Employee Certificate", title):
#         #     return
        
#             doc.append(CERT_TABLE, {
#                 CERT_NAME_FIELD: title,
#                 CERT_ATTACH_FIELD: url,
#             })
#             existing.add(url)

#     # All Job Offers of this applicant (including this one if already saved)
#     offers = frappe.get_all(
#         "Job Offer",
#         filters={"job_applicant": doc.job_applicant},
#         pluck="name",
#     )
#     if doc.name and doc.name not in offers:
#         offers.append(doc.name)

#     # 1. Trial Workshop Interview -> interview_evaluation_report
#     names = {doc.applicant_name, doc.job_applicant, *offers}
#     names.discard(None)

#     trial_reports = frappe.get_all(
#         "Trial Workshop Interview",
#         filters={
#             "docstatus": 1,
#             "candidate_name": ["in", list(names)],
#         },
#         fields=["interview_evaluation_report"],
#         order_by="creation asc",
#     )
#     for t in trial_reports:
#         add_row("Trial Workshop Interview Report", t.interview_evaluation_report)

#     # 2. Interview Feedback -> custom_interview_evaluation_report
#     feedbacks = frappe.get_all(
#         "Interview Feedback",
#         filters={"job_applicant": doc.job_applicant, "docstatus": 1},
#         fields=["custom_interview_evaluation_report"],
#     )
#     for f in feedbacks:
#         add_row("Interview Evaluation Report", f.custom_interview_evaluation_report)

#     # 3. Interview (by round) -> custom_interview_evaluation_report
#     #    Adnoc Medical                         -> "Adnoc Medical Report"
#     #    Direct Interview - Fleet Coordinator  -> "Interview Evaluation Report"
#     #    docstatus < 2 so Draft and Submitted interviews are included.
#     interviews = frappe.get_all(
#         "Interview",
#         filters={
#             "job_applicant": doc.job_applicant,
#             "docstatus": ["<", 2],
#             "interview_round": ["in", list(INTERVIEW_ROUND_CERTS)],
#         },
#         fields=["interview_round", "custom_interview_evaluation_report"],
#         order_by="creation asc",
#     )
#     for i in interviews:
#         add_row(
#             INTERVIEW_ROUND_CERTS.get(i.interview_round),
#             i.custom_interview_evaluation_report,
#         )


# def sync_passport_certificate(doc, method=None):
#     passport_no = doc.get("custom_passport_no")
#     passport_exp = doc.get("custom_passport_exp")

#     row = next(
#         (r for r in doc.get(CERT_TABLE) or [] if r.get(CERT_NAME_FIELD) == PASSPORT_CERT),
#         None,
#     )

#     if not passport_no and not passport_exp:
#         if row:
#             doc.remove(row)
#         return

#     if not row:
#         row = doc.append(CERT_TABLE, {CERT_NAME_FIELD: PASSPORT_CERT})

#     row.reference_no = passport_no
#     row.date_of_expiry = passport_exp

#     if passport_exp:
#         row.status = "Expired" if getdate(passport_exp) < getdate(today()) else "Active"


# @frappe.whitelist()
# def get_interview_details(job_applicant):
#     """Latest non-empty values from this applicant's interviews."""
#     result = {}
#     if not job_applicant:
#         return result

#     interviews = frappe.get_all(
#         "Interview",
#         filters={"job_applicant": job_applicant, "docstatus": ["<", 2]},
#         fields=[
#             "custom_visa_status",
#             "custom_visa_expiry_date",
#             "custom_uae_driving_experience",
#         ],
#         order_by="creation desc",
#     )

#     # newest interview first; keep the first non-empty value for each field
#     for i in interviews:
#         if i.custom_visa_status and "custom_visa_status" not in result:
#             result["custom_visa_status"] = i.custom_visa_status
#         if i.custom_visa_expiry_date and "custom_visa_expiry" not in result:
#             result["custom_visa_expiry"] = i.custom_visa_expiry_date
#         if i.custom_uae_driving_experience and "custom_driving_license_exp" not in result:
#             result["custom_driving_license_exp"] = flt(i.custom_uae_driving_experience)

#     return result


# def fetch_interview_details(doc, method=None):
#     """Fill empty fields on a draft Job Offer from the Interview."""
#     if not doc.job_applicant or doc.docstatus != 0:
#         return

#     for field, value in get_interview_details(doc.job_applicant).items():
#         if not doc.get(field):
#             doc.set(field, value)



# # import frappe
# # from frappe import _
# # from frappe.utils import get_url_to_form, getdate, today, flt

# # DOCTYPE = "Job Offer"

# # # Workflow states
# # DRAFT = "Draft"
# # PENDING_HR = "Pending HR Approval"
# # PENDING_DEPARTMENT = "Pending Department Approval"
# # AWAITING_HR_ACCEPTANCE = "Awaiting HR Acceptance"
# # PENDING_HR_REVERIFICATION = "Pending HR Re-Verification"
# # PENDING_GM = "Pending GM Approval"
# # APPROVED = "Approved"
# # REJECTED = "Rejected"

# # # Roles notified when the Job Offer is fully approved (visa processing can start).
# # # Add "HR Manager" here if HR Managers should also receive it.
# # APPROVED_NOTIFY_ROLES = ("General Manager", "HR User")

# # CERT_TABLE = "custom_certificates"
# # CERT_NAME_FIELD = "certification_name"   # change to your child table's real fieldnames
# # CERT_ATTACH_FIELD = "attachment"         # must be an Attach field
# # PASSPORT_CERT = "Passport"               # must exist in Employee Certificate

# # FLEET_ROUND = "Direct Interview - Fleet Coordinator"

# # # Interview round -> row title in the certificates table.
# # # Every title here must exist in Employee Certificate (if certification_name is a Link).
# # INTERVIEW_ROUND_CERTS = {
# #     "Adnoc Medical": "Adnoc Medical Report",
# #     FLEET_ROUND: "Interview Evaluation Report",
# # }

# # # Fleet Coordinator interview field -> Job Offer field
# # INTERVIEW_TO_OFFER_FIELDS = {
# #     "custom_visa_status": "custom_visa_status",
# #     "custom_visa_expiry_date": "custom_visa_expiry",
# #     "custom_dob": "custom_dob",
# #     "custom_passport_expiry": "custom_passport_exp",
# #     "custom_uae_driving_experience": "custom_driving_license_exp",
# # }

# # # Interview visa status value -> Job Offer visa status value (if the names differ)
# # VISA_STATUS_MAP = {
# #     "Visit": "Visit Visa",
# # }


# # def get_users_with_role(role):
# #     return frappe.get_all(
# #         "Has Role",
# #         filters={"role": role, "parenttype": "User"},
# #         pluck="parent",
# #     )


# # def get_workflow_recipients(doc, state):
# #     """
# #     Return the users who should receive notification
# #     for the newly entered workflow state.
# #     """

# #     users = []

# #     # HR Manager approval
# #     if state == PENDING_HR:
# #         users = get_users_with_role("HR Manager")

# #     # Selected Department Manager
# #     elif state == PENDING_DEPARTMENT:
# #         manager = doc.custom_department_manager
# #         if manager:
# #             users = [manager]

# #     # General Manager approval
# #     elif state == PENDING_GM:
# #         users = get_users_with_role("General Manager")

# #     # HR User acceptance
# #     elif state == AWAITING_HR_ACCEPTANCE:
# #         users = get_users_with_role("HR User")

# #     # HR Manager re-verification
# #     elif state == PENDING_HR_REVERIFICATION:
# #         users = get_users_with_role("HR Manager")

# #     # Final approval: notify GM and HR users to start visa processing
# #     elif state == APPROVED:
# #         for role in APPROVED_NOTIFY_ROLES:
# #             users += get_users_with_role(role)

# #     # Rejected: notify the creator
# #     elif state == REJECTED:
# #         if doc.owner:
# #             users = [doc.owner]

# #     # Remove duplicates, disabled users and Administrator
# #     recipients = []

# #     for user in set(users):

# #         if not user or user == "Administrator":
# #             continue

# #         enabled = frappe.db.get_value("User", user, "enabled")

# #         if enabled:
# #             recipients.append(user)

# #     return recipients


# # def send_job_offer_notification(doc, user, state):
# #     """
# #     Send both system notification and email.
# #     """

# #     state_messages = {
# #         PENDING_HR: "A Job Offer requires your HR approval.",
# #         PENDING_DEPARTMENT: "A Job Offer requires your Department approval.",
# #         PENDING_GM: "A Job Offer requires your approval.",
# #         AWAITING_HR_ACCEPTANCE: "A Job Offer is waiting for HR acceptance.",
# #         PENDING_HR_REVERIFICATION: "A Job Offer requires HR re-verification.",
# #         APPROVED: (
# #             "The Job Offer approval process is complete. "
# #             "You can now start the visa processing for this employee."
# #         ),
# #         REJECTED: "The Job Offer has been rejected.",
# #     }

# #     message = state_messages.get(state)

# #     if not message:
# #         return

# #     user_email = frappe.db.get_value("User", user, "email")

# #     if state == APPROVED:
# #         subject = f"Job Offer Approved - Start Visa Processing ({doc.name})"
# #     else:
# #         subject = f"Job Offer Workflow - {state}"

# #     document_url = get_url_to_form(DOCTYPE, doc.name)

# #     email_message = f"""
# #         <p>Hello,</p>

# #         <p>{message}</p>

# #         <p>
# #             <b>Job Offer:</b> {frappe.utils.escape_html(doc.name)}<br>
# #             <b>Candidate:</b> {frappe.utils.escape_html(doc.applicant_name or "")}<br>
# #             <b>Department:</b> {frappe.utils.escape_html(doc.custom_department or "")}<br>
# #             <b>Staff Category:</b> {frappe.utils.escape_html(doc.custom_staff_category or "")}<br>
# #             <b>Current Stage:</b> {frappe.utils.escape_html(state)}
# #         </p>

# #         <p>
# #             <a href="{document_url}">Open Job Offer</a>
# #         </p>

# #         <p>Thank you.</p>
# #     """

# #     # 1. Create system notification
# #     try:
# #         notification = frappe.get_doc({
# #             "doctype": "Notification Log",
# #             "for_user": user,
# #             "from_user": frappe.session.user,
# #             "type": "Alert",
# #             "document_type": DOCTYPE,
# #             "document_name": doc.name,
# #             "subject": subject,
# #             "email_content": message,
# #         })

# #         notification.insert(ignore_permissions=True)

# #     except Exception:
# #         frappe.log_error(
# #             frappe.get_traceback(),
# #             "Job Offer System Notification Error"
# #         )

# #     # 2. Send email separately
# #     if user_email:

# #         try:
# #             frappe.sendmail(
# #                 recipients=[user_email],
# #                 subject=subject,
# #                 message=email_message,
# #                 reference_doctype=DOCTYPE,
# #                 reference_name=doc.name,
# #                 now=True,
# #             )

# #         except Exception:
# #             frappe.log_error(
# #                 frappe.get_traceback(),
# #                 "Job Offer Email Notification Error"
# #             )


# # def notify_job_offer_workflow_change(doc, method=None):
# #     """
# #     Send notifications only when workflow state changes.
# #     """

# #     if doc.doctype != DOCTYPE:
# #         return

# #     old_doc = doc.get_doc_before_save()

# #     if not old_doc:
# #         return

# #     old_state = old_doc.get("workflow_state")
# #     new_state = doc.get("workflow_state")

# #     # Do not send notifications for normal field updates.
# #     if old_state == new_state:
# #         return

# #     recipients = get_workflow_recipients(doc, new_state)

# #     for user in recipients:
# #         send_job_offer_notification(doc, user, new_state)


# # def job_offer_on_update(doc, method=None):

# #     # System and email notifications
# #     notify_job_offer_workflow_change(doc, method)


# # def validate_job_offer_workflow(doc, method=None):
# #     """Validate Job Offer rejection and record the rejecting user."""

# #     if doc.doctype != DOCTYPE:
# #         return

# #     old_doc = doc.get_doc_before_save()

# #     if not old_doc:
# #         return

# #     old_state = old_doc.get("workflow_state")
# #     new_state = doc.get("workflow_state")

# #     # When the Job Offer is rejected
# #     if new_state == REJECTED and old_state != REJECTED:

# #         # Rejection reason is mandatory
# #         if not doc.custom_rejection_reason:
# #             frappe.throw(
# #                 _("Please enter the Rejection Reason before rejecting this Job Offer.")
# #             )

# #         # Automatically record the logged-in user
# #         doc.custom_rejected_by = frappe.session.user


# # def fetch_interview_reports(doc, method=None):
# #     # only touch drafts / new docs
# #     if not doc.job_applicant or doc.docstatus != 0:
# #         return

# #     existing = {row.get(CERT_ATTACH_FIELD) for row in doc.get(CERT_TABLE) or []}

# #     def add_row(title, url):
# #         if not url or url in existing:
# #             return

# #         # skip instead of failing the save if the certificate type doesn't exist
# #         if not frappe.db.exists("Employee Certificate", title):
# #             return

# #         doc.append(CERT_TABLE, {
# #             CERT_NAME_FIELD: title,
# #             CERT_ATTACH_FIELD: url,
# #         })
# #         existing.add(url)

# #     # All Job Offers of this applicant (including this one if already saved)
# #     offers = frappe.get_all(
# #         "Job Offer",
# #         filters={"job_applicant": doc.job_applicant},
# #         pluck="name",
# #     )
# #     if doc.name and doc.name not in offers:
# #         offers.append(doc.name)

# #     # 1. Trial Workshop Interview -> interview_evaluation_report
# #     names = {doc.applicant_name, doc.job_applicant, *offers}
# #     names.discard(None)

# #     trial_reports = frappe.get_all(
# #         "Trial Workshop Interview",
# #         filters={
# #             "docstatus": 1,
# #             "candidate_name": ["in", list(names)],
# #         },
# #         fields=["interview_evaluation_report"],
# #         order_by="creation asc",
# #     )
# #     for t in trial_reports:
# #         add_row("Trial Workshop Interview Report", t.interview_evaluation_report)

# #     # 2. Interview Feedback -> custom_interview_evaluation_report
# #     feedbacks = frappe.get_all(
# #         "Interview Feedback",
# #         filters={"job_applicant": doc.job_applicant, "docstatus": 1},
# #         fields=["custom_interview_evaluation_report"],
# #     )
# #     for f in feedbacks:
# #         add_row("Interview Evaluation Report", f.custom_interview_evaluation_report)

# #     # 3. Interview (by round) -> custom_interview_evaluation_report
# #     #    Adnoc Medical                         -> "Adnoc Medical Report"
# #     #    Direct Interview - Fleet Coordinator  -> "Interview Evaluation Report"
# #     #    docstatus < 2 so Draft and Submitted interviews are included.
# #     interviews = frappe.get_all(
# #         "Interview",
# #         filters={
# #             "job_applicant": doc.job_applicant,
# #             "docstatus": ["<", 2],
# #             "interview_round": ["in", list(INTERVIEW_ROUND_CERTS)],
# #         },
# #         fields=["interview_round", "custom_interview_evaluation_report"],
# #         order_by="creation asc",
# #     )
# #     for i in interviews:
# #         add_row(
# #             INTERVIEW_ROUND_CERTS.get(i.interview_round),
# #             i.custom_interview_evaluation_report,
# #         )


# # def sync_passport_certificate(doc, method=None):
# #     passport_no = doc.get("custom_passport_no")
# #     passport_exp = doc.get("custom_passport_exp")

# #     row = next(
# #         (r for r in doc.get(CERT_TABLE) or [] if r.get(CERT_NAME_FIELD) == PASSPORT_CERT),
# #         None,
# #     )

# #     if not passport_no and not passport_exp:
# #         if row:
# #             doc.remove(row)
# #         return

# #     if not row:
# #         row = doc.append(CERT_TABLE, {CERT_NAME_FIELD: PASSPORT_CERT})

# #     row.reference_no = passport_no
# #     row.date_of_expiry = passport_exp

# #     if passport_exp:
# #         row.status = "Expired" if getdate(passport_exp) < getdate(today()) else "Active"


# # @frappe.whitelist()
# # def get_interview_details(job_applicant):
# #     """
# #     Latest non-empty values from this applicant's
# #     'Direct Interview - Fleet Coordinator' interview,
# #     returned with Job Offer fieldnames as keys.
# #     """
# #     result = {}
# #     if not job_applicant:
# #         return result

# #     interviews = frappe.get_all(
# #         "Interview",
# #         filters={
# #             "job_applicant": job_applicant,
# #             "docstatus": ["<", 2],
# #             "interview_round": FLEET_ROUND,
# #         },
# #         fields=list(INTERVIEW_TO_OFFER_FIELDS),
# #         order_by="creation desc",
# #     )

# #     # newest interview first; keep the first non-empty value for each field
# #     for i in interviews:
# #         for source, target in INTERVIEW_TO_OFFER_FIELDS.items():
# #             value = i.get(source)
# #             if value and target not in result:
# #                 result[target] = value

# #     # Visa status: map the name, and skip it if the Job Offer field
# #     # doesn't have that option (avoids a save error).
# #     visa = result.get("custom_visa_status")
# #     if visa:
# #         visa = VISA_STATUS_MAP.get(visa, visa)
# #         field = frappe.get_meta(DOCTYPE).get_field("custom_visa_status")
# #         options = [o.strip() for o in (field.options or "").split("\n")] if field else []
# #         if visa in options:
# #             result["custom_visa_status"] = visa
# #         else:
# #             result.pop("custom_visa_status")

# #     if "custom_driving_license_exp" in result:
# #         result["custom_driving_license_exp"] = flt(result["custom_driving_license_exp"])

# #     return result


# # def fetch_interview_details(doc, method=None):
# #     """
# #     On a draft Job Offer, copy visa status, DOB, visa expiry, passport expiry
# #     and driving experience from the Fleet Coordinator interview.
# #     Only fields that have a value in the interview are updated.
# #     """
# #     if not doc.job_applicant or doc.docstatus != 0:
# #         return

# #     for field, value in get_interview_details(doc.job_applicant).items():
# #         doc.set(field, value)


import frappe
from frappe import _
from frappe.utils import get_url_to_form, getdate, today, flt

DOCTYPE = "Job Offer"

# Workflow states
DRAFT = "Draft"
PENDING_HR = "Pending HR Approval"
PENDING_DEPARTMENT = "Pending Department Approval"
AWAITING_HR_ACCEPTANCE = "Awaiting HR Acceptance"
PENDING_HR_REVERIFICATION = "Pending HR Re-Verification"
PENDING_GM = "Pending GM Approval"
APPROVED = "Approved"
REJECTED = "Rejected"

# Roles notified when the Job Offer is fully approved (visa processing can start).
# Add "HR Manager" here if HR Managers should also receive it.
APPROVED_NOTIFY_ROLES = ("General Manager", "HR User")

CERT_TABLE = "custom_certificates"
CERT_NAME_FIELD = "certification_name"   # change to your child table's real fieldnames
CERT_ATTACH_FIELD = "attachment"         # must be an Attach field
PASSPORT_CERT = "Passport"               # must exist in Employee Certificate

FLEET_ROUND = "Direct Interview - Fleet Coordinator"

# Interview round -> row title in the certificates table.
INTERVIEW_ROUND_CERTS = {
    "Adnoc Medical": "Adnoc Medical Report",
    FLEET_ROUND: "Interview Evaluation Report",
}

# Fleet Coordinator interview field -> Job Offer field
# Fleet Coordinator interview field -> Job Offer field
INTERVIEW_TO_OFFER_FIELDS = {
    "custom_visa_status": "custom_visa_status",
    "custom_visa_expiry_date": "custom_visa_expiry",
    "custom_dob": "custom_dob",
    "custom_age": "custom_age",
    "custom_passport_expiry": "custom_passport_exp",
    # "custom_driving_expiry_date": "custom_driving_license_exp",   # <- set the Job Offer fieldname
    "custom_uae_driving_experience": "custom_driving_license_exp",
    "custom_notice_period_required": "custom_notice_period"
}

def get_users_with_role(role):
    return frappe.get_all(
        "Has Role",
        filters={"role": role, "parenttype": "User"},
        pluck="parent",
    )


def get_trial_workshop_mobile(doc):
    """Latest non-empty mobile number from this applicant's Trial Workshop Interview."""
    names = {doc.applicant_name, doc.job_applicant}
    names.discard(None)

    if not names:
        return None

    rows = frappe.get_all(
        "Trial Workshop Interview",
        filters={
            "docstatus": 1,
            "candidate_name": ["in", list(names)],
            "mob_no": ["is", "set"],
        },
        fields=["mob_no"],
        order_by="creation desc",
        limit=1,
    )

    return rows[0].mob_no if rows else None


def get_workflow_recipients(doc, state):
    """
    Return the users who should receive notification
    for the newly entered workflow state.
    """

    users = []

    # HR Manager approval
    if state == PENDING_HR:
        users = get_users_with_role("HR Manager")

    # Selected Department Manager
    elif state == PENDING_DEPARTMENT:
        manager = doc.custom_department_manager
        if manager:
            users = [manager]

    # General Manager approval
    elif state == PENDING_GM:
        users = get_users_with_role("General Manager")

    # HR User acceptance
    elif state == AWAITING_HR_ACCEPTANCE:
        users = get_users_with_role("HR User")

    # HR Manager re-verification
    elif state == PENDING_HR_REVERIFICATION:
        users = get_users_with_role("HR Manager")

    # Final approval: notify GM and HR users to start visa processing
    elif state == APPROVED:
        for role in APPROVED_NOTIFY_ROLES:
            users += get_users_with_role(role)

    # Rejected: notify the creator
    elif state == REJECTED:
        if doc.owner:
            users = [doc.owner]

    # Remove duplicates, disabled users and Administrator
    recipients = []

    for user in set(users):

        if not user or user == "Administrator":
            continue

        enabled = frappe.db.get_value("User", user, "enabled")

        if enabled:
            recipients.append(user)

    return recipients


def send_job_offer_notification(doc, user, state):
    """
    Send both system notification and email.
    """

    state_messages = {
        PENDING_HR: "A Job Offer requires your HR approval.",
        PENDING_DEPARTMENT: "A Job Offer requires your Department approval.",
        PENDING_GM: "A Job Offer requires your approval.",
        AWAITING_HR_ACCEPTANCE: "A Job Offer is waiting for HR acceptance.",
        PENDING_HR_REVERIFICATION: "A Job Offer requires HR re-verification.",
        APPROVED: (
            "The Job Offer approval process is complete. "
            "You can now start the visa processing for this employee."
        ),
        REJECTED: "The Job Offer has been rejected.",
    }

    message = state_messages.get(state)

    if not message:
        return

    user_email = frappe.db.get_value("User", user, "email")

    if state == APPROVED:
        subject = f"Job Offer Approved - Start Visa Processing ({doc.name})"
    else:
        subject = f"Job Offer Workflow - {state}"

    document_url = get_url_to_form(DOCTYPE, doc.name)

    email_message = f"""
        <p>Hello,</p>

        <p>{message}</p>

        <p>
            <b>Job Offer:</b> {frappe.utils.escape_html(doc.name)}<br>
            <b>Candidate:</b> {frappe.utils.escape_html(doc.applicant_name or "")}<br>
            <b>Department:</b> {frappe.utils.escape_html(doc.custom_department or "")}<br>
            <b>Staff Category:</b> {frappe.utils.escape_html(doc.custom_staff_category or "")}<br>
            <b>Current Stage:</b> {frappe.utils.escape_html(state)}
        </p>

        <p>
            <a href="{document_url}">Open Job Offer</a>
        </p>

        <p>Thank you.</p>
    """

    # 1. Create system notification
    try:
        notification = frappe.get_doc({
            "doctype": "Notification Log",
            "for_user": user,
            "from_user": frappe.session.user,
            "type": "Alert",
            "document_type": DOCTYPE,
            "document_name": doc.name,
            "subject": subject,
            "email_content": message,
        })

        notification.insert(ignore_permissions=True)

    except Exception:
        frappe.log_error(
            frappe.get_traceback(),
            "Job Offer System Notification Error"
        )

    # 2. Send email separately
    if user_email:

        try:
            frappe.sendmail(
                recipients=[user_email],
                subject=subject,
                message=email_message,
                reference_doctype=DOCTYPE,
                reference_name=doc.name,
                now=True,
            )

        except Exception:
            frappe.log_error(
                frappe.get_traceback(),
                "Job Offer Email Notification Error"
            )


def notify_job_offer_workflow_change(doc, method=None):
    """
    Send notifications only when workflow state changes.
    """

    if doc.doctype != DOCTYPE:
        return

    old_doc = doc.get_doc_before_save()

    if not old_doc:
        return

    old_state = old_doc.get("workflow_state")
    new_state = doc.get("workflow_state")

    # Do not send notifications for normal field updates.
    if old_state == new_state:
        return

    recipients = get_workflow_recipients(doc, new_state)

    for user in recipients:
        send_job_offer_notification(doc, user, new_state)


def job_offer_on_update(doc, method=None):

    # System and email notifications
    notify_job_offer_workflow_change(doc, method)


def validate_job_offer_workflow(doc, method=None):
    """Validate Job Offer rejection and record the rejecting user."""

    if doc.doctype != DOCTYPE:
        return

    old_doc = doc.get_doc_before_save()

    if not old_doc:
        return

    old_state = old_doc.get("workflow_state")
    new_state = doc.get("workflow_state")

    # When the Job Offer is rejected
    if new_state == REJECTED and old_state != REJECTED:

        # Rejection reason is mandatory
        if not doc.custom_rejection_reason:
            frappe.throw(
                _("Please enter the Rejection Reason before rejecting this Job Offer.")
            )

        # Automatically record the logged-in user
        doc.custom_rejected_by = frappe.session.user


def get_cert_link_doctype():
    """
    Doctype that the certificate name field links to
    (read from the child table, so no name is hard-coded).
    Returns None if the field is not a Link.
    """
    table_field = frappe.get_meta(DOCTYPE).get_field(CERT_TABLE)
    if not table_field:
        return None

    name_field = frappe.get_meta(table_field.options).get_field(CERT_NAME_FIELD)
    if name_field and name_field.fieldtype == "Link":
        return name_field.options

    return None


# def fetch_interview_reports(doc, method=None):
#     # only touch drafts / new docs
#     if not doc.job_applicant or doc.docstatus != 0:
#         return

#     existing = {row.get(CERT_ATTACH_FIELD) for row in doc.get(CERT_TABLE) or []}
#     cert_doctype = get_cert_link_doctype()

#     # def add_row(title, url):
#     #     # nothing to add
#     #     if not url or url in existing:
#     #         return

#     #     # skip (instead of failing the save) if the certificate name doesn't exist
#     #     if cert_doctype and not frappe.db.exists(cert_doctype, title):
#     #         return

#     #     doc.append(CERT_TABLE, {
#     #         CERT_NAME_FIELD: title,
#     #         CERT_ATTACH_FIELD: url,
#     #     })
#     #     existing.add(url)

#     def add_row(title, url):
#         if not url or url in existing:
#             return

#         if cert_doctype and not frappe.db.exists(cert_doctype, title):
#             frappe.msgprint(
#                 _("Certificate type '{0}' does not exist, so its attachment was not added.").format(title),
#                 indicator="orange",
#                 alert=True,
#             )
#             return

#     doc.append(CERT_TABLE, {CERT_NAME_FIELD: title, CERT_ATTACH_FIELD: url})
#     existing.add(url)

#     # All Job Offers of this applicant (including this one if already saved)
#     offers = frappe.get_all(
#         "Job Offer",
#         filters={"job_applicant": doc.job_applicant},
#         pluck="name",
#     )
#     if doc.name and doc.name not in offers:
#         offers.append(doc.name)

#     # 1. Trial Workshop Interview -> interview_evaluation_report
#     names = {doc.applicant_name, doc.job_applicant, *offers}
#     names.discard(None)

#     trial_reports = frappe.get_all(
#         "Trial Workshop Interview",
#         filters={
#             "docstatus": 1,
#             "candidate_name": ["in", list(names)],
#         },
#         fields=["interview_evaluation_report"],
#         order_by="creation asc",
#     )
#     for t in trial_reports:
#         add_row("Trial Workshop Interview Report", t.interview_evaluation_report)

#     # 2. Interview Feedback -> custom_interview_evaluation_report
#     feedbacks = frappe.get_all(
#         "Interview Feedback",
#         filters={"job_applicant": doc.job_applicant, "docstatus": 1},
#         fields=["custom_interview_evaluation_report"],
#     )
#     for f in feedbacks:
#         add_row("Interview Evaluation Report", f.custom_interview_evaluation_report)

#     # 3. Interview (by round) -> custom_interview_evaluation_report
#     #    Adnoc Medical                         -> "Adnoc Medical Report"
#     #    Direct Interview - Fleet Coordinator  -> "Interview Evaluation Report"
#     #    docstatus < 2 so Draft and Submitted interviews are included.
#     interviews = frappe.get_all(
#         "Interview",
#         filters={
#             "job_applicant": doc.job_applicant,
#             "docstatus": ["<", 2],
#             "interview_round": ["in", list(INTERVIEW_ROUND_CERTS)],
#         },
#         fields=["interview_round", "custom_interview_evaluation_report"],
#         order_by="creation asc",
#     )
#     for i in interviews:
#         add_row(
#             INTERVIEW_ROUND_CERTS.get(i.interview_round),
#             i.custom_interview_evaluation_report,
#         )



def fetch_interview_reports(doc, method=None):
    # only touch drafts / new docs
    if not doc.job_applicant or doc.docstatus != 0:
        return

    existing = {row.get(CERT_ATTACH_FIELD) for row in doc.get(CERT_TABLE) or []}
    cert_doctype = get_cert_link_doctype()

    def add_row(title, url):
        # nothing to add
        if not url or url in existing:
            return

        # skip (instead of failing the save) if the certificate name doesn't exist
        if cert_doctype and not frappe.db.exists(cert_doctype, title):
            frappe.msgprint(
                _("Certificate type '{0}' does not exist, so its attachment was not added.").format(title),
                indicator="orange",
                alert=True,
            )
            return

        doc.append(CERT_TABLE, {
            CERT_NAME_FIELD: title,
            CERT_ATTACH_FIELD: url,
        })
        existing.add(url)

    # All Job Offers of this applicant (including this one if already saved)
    offers = frappe.get_all(
        "Job Offer",
        filters={"job_applicant": doc.job_applicant},
        pluck="name",
    )
    if doc.name and doc.name not in offers:
        offers.append(doc.name)

    # 1. Trial Workshop Interview -> interview_evaluation_report
    names = {doc.applicant_name, doc.job_applicant, *offers}
    names.discard(None)

    trial_reports = frappe.get_all(
        "Trial Workshop Interview",
        filters={
            "docstatus": 1,
            "candidate_name": ["in", list(names)],
        },
        fields=["interview_evaluation_report"],
        order_by="creation asc",
    )
    for t in trial_reports:
        add_row("Trial Workshop Interview Report", t.interview_evaluation_report)

    # 2. Interview Feedback -> custom_interview_evaluation_report
    feedbacks = frappe.get_all(
        "Interview Feedback",
        filters={"job_applicant": doc.job_applicant, "docstatus": 1},
        fields=["custom_interview_evaluation_report"],
    )
    for f in feedbacks:
        add_row("Interview Evaluation Report", f.custom_interview_evaluation_report)

    # 3. Interview (by round) -> custom_interview_evaluation_report
    interviews = frappe.get_all(
        "Interview",
        filters={
            "job_applicant": doc.job_applicant,
            "docstatus": ["<", 2],
            "interview_round": ["in", list(INTERVIEW_ROUND_CERTS)],
        },
        fields=["interview_round", "custom_interview_evaluation_report"],
        order_by="creation asc",
    )
    for i in interviews:
        add_row(
            INTERVIEW_ROUND_CERTS.get(i.interview_round),
            i.custom_interview_evaluation_report,
        )


def sync_passport_certificate(doc, method=None):
    passport_no = doc.get("custom_passport_no")
    passport_exp = doc.get("custom_passport_exp")

    row = next(
        (r for r in doc.get(CERT_TABLE) or [] if r.get(CERT_NAME_FIELD) == PASSPORT_CERT),
        None,
    )

    if not passport_no and not passport_exp:
        if row:
            doc.remove(row)
        return

    if not row:
        row = doc.append(CERT_TABLE, {CERT_NAME_FIELD: PASSPORT_CERT})

    row.reference_no = passport_no
    row.date_of_expiry = passport_exp

    if passport_exp:
        row.status = "Expired" if getdate(passport_exp) < getdate(today()) else "Active"


def match_option(value, options):
    """
    Find the Job Offer select option that matches an Interview value.
    Case-insensitive; also matches by prefix, so 'Employment' finds 'Employment visa'.
    """
    wanted = (value or "").strip().lower()
    options = [o.strip() for o in options if o and o.strip()]

    for option in options:
        if option.lower() == wanted:
            return option

    for option in options:
        if option.lower().startswith(wanted):
            return option

    return None


@frappe.whitelist()
def get_interview_details(job_applicant):
    """
    Latest non-empty values from this applicant's
    'Direct Interview - Fleet Coordinator' interview,
    returned with Job Offer fieldnames as keys.
    """
    result = {}
    if not job_applicant:
        return result

    interviews = frappe.get_all(
        "Interview",
        filters={
            "job_applicant": job_applicant,
            "docstatus": ["<", 2],
            "interview_round": FLEET_ROUND,
        },
        fields=list(INTERVIEW_TO_OFFER_FIELDS),
        order_by="creation desc",
    )

    # newest interview first; keep the first non-empty value for each field
    for i in interviews:
        for source, target in INTERVIEW_TO_OFFER_FIELDS.items():
            value = i.get(source)
            if value and target not in result:
                result[target] = value

    # Visa status: find the matching option on the Job Offer
    # (e.g. 'Employment' -> 'Employment visa'); skip it if nothing matches.
    visa = result.get("custom_visa_status")
    if visa:
        field = frappe.get_meta(DOCTYPE).get_field("custom_visa_status")
        options = (field.options or "").split("\n") if field else []
        matched = match_option(visa, options)
        if matched:
            result["custom_visa_status"] = matched
        else:
            result.pop("custom_visa_status")

    if "custom_driving_license_exp" in result:
        result["custom_driving_license_exp"] = flt(result["custom_driving_license_exp"])

    return result


# def fetch_interview_details(doc, method=None):
#     """
#     On a draft Job Offer, copy visa status, DOB, visa expiry, passport expiry
#     and driving experience from the Fleet Coordinator interview.
#     Only fields that have a value in the interview are updated.
#     """
#     if not doc.job_applicant or doc.docstatus != 0:
#         return

#     for field, value in get_interview_details(doc.job_applicant).items():
#         doc.set(field, value)


def fetch_interview_details(doc, method=None):
    if not doc.job_applicant or doc.docstatus != 0:
        return

    for field, value in get_interview_details(doc.job_applicant).items():
        doc.set(field, value)

    # Mobile number from the Trial Workshop Interview
    mob_no = get_trial_workshop_mobile(doc)
    if mob_no:
        doc.custom_mob_no = mob_no