
# Copyright (c) 2026, osama.ahmed@deliverydevs.com and contributors
# For license information, please see license.txt
from urllib.parse import urlparse, parse_qs

import frappe
from frappe.model.document import Document
from frappe.utils import add_days, add_months, getdate, today

class VisaProcessing(Document):

    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from frappe.types import DF
        from hrms.hr.doctype.job_offer_term.job_offer_term import JobOfferTerm
        from orion_erp.orion_erp.doctype.additional_allowances.additional_allowances import AdditionalAllowances
        from orion_erp.orion_erp.doctype.certificate_amount.certificate_amount import CertificateAmount
        from orion_erp.orion_erp.doctype.confidental_certificates.confidental_certificates import ConfidentalCertificates
        from orion_erp.orion_erp.doctype.employee_cdt.employee_cdt import Employeecdt

        adnoc_medical: DF.Literal["", "Fit to Work", "Remedical - Fit to work", "NA", "Pending", "Unfit", "Remedical"]
        candidate_name: DF.Data
        certificates: DF.Table[Employeecdt]
        change_status_approval: DF.Literal["Pending", "Approved", "Rejected", "Not Required"]
        change_status_approval_date: DF.Date | None
        contract_signature: DF.Literal["", "Yes", "No"]
        current_passport_location: DF.Literal["", "In", "Out", "With Previous Employer", "Employee"]
        custom_additional_allowance: DF.Table[AdditionalAllowances]
        date_of_selection: DF.Date | None
        department: DF.Link | None
        documents: DF.Literal["", "Received", "Not Received"]
        expense_table: DF.Table[CertificateAmount]
        icp_fine_start_date: DF.Date | None
        job_applicant: DF.Link
        job_offer_terms: DF.Table[JobOfferTerm]
        job_trade: DF.Literal["", "HEAVY BUS DRIVER", "LIGHT VEHICLE DRIVER", "HEAVY TRUCK DRIVER", "CLEANER", "MECHANIC"]
        joining_date: DF.Date | None
        joining_status: DF.Data | None
        labour_application: DF.Literal["", "Yes", "No"]
        last_updated_by: DF.Date | None
        medical_insurance: DF.Literal["", "Yes", "No"]
        nationality: DF.Link
        notes: DF.SmallText | None
        offer_letter: DF.Literal["", "pending", "Accepted", "Not Issued", "Issued but not Accepted Yet"]
        operation_departments: DF.Literal["Rental Onshore", "Rental Offshore", "Tankering", "Solid Waste", "Pest Control"]
        processing_requirement: DF.Literal["", "Work Permit Only", "Work Permit + Visa Processing", "Temporary Work Permit"]
        re_medical: DF.SmallText | None
        reason_for_unfit: DF.Data | None
        rejection_reason: DF.SmallText | None
        remarks: DF.SmallText | None
        salary_start_date: DF.Date | None
        sent_to_operations: DF.Check
        site_mobilization: DF.Date | None
        skill_type: DF.Literal["Skilled", "Unskilled"]
        staff_category: DF.Data | None
        status: DF.Literal["", "Approved", "Rejected", "In Progress"]
        status_change: DF.Literal["", "Yes", "No"]
        table_euhb: DF.Table[ConfidentalCertificates]
        temporary_work_permit_applied: DF.Literal["", "Yes", "No"]
        temporary_work_permit_expiry: DF.Literal["6 months", "1 year", "2 year"]
        total_expense: DF.Currency
        training_card: DF.Literal["", "Yes", "No", "Pending"]
        visa_application: DF.Literal["", "Yes", "No", "Rejected"]
        visa_cancelled_date: DF.Date | None
        visa_medical: DF.Literal["", "Yes", "No", "Failed"]
        visa_stamping: DF.Literal["", "Yes", "No"]
        visa_status: DF.Literal["", "Visit Visa", "Tourist Visa", "Employment Visa", "Family Visa", "Golden Visa", "Freelance Visa", "Student Visa", "Residence Visa", "Visa Under Process", "Visa Expired", "Cancelled Visa", "Visa Not Available"]
    # end: auto-generated types

    def validate(self):
        self.validate_duplicate_job_applicant()

    def validate_duplicate_job_applicant(self):
        if not self.job_applicant:
            return

        existing = frappe.db.exists(
            "Visa Processing",
            {
                "job_applicant": self.job_applicant,
                "name": ["!=", self.name]
            }
        )

        if existing:
            frappe.throw(
                "Visa Processing already exists for this Job Applicant. "
                "Only one Visa Processing record is allowed."
            )

    def on_update(self):
        sync_from_visa_processing(self)
        # Send once, on the save where status becomes Approved
        if self.status == "Approved" and self.has_value_changed("status"):
            send_visa_completed_mail(self)

        

    def on_update_after_submit(self):
        sync_from_visa_processing(self)

############################### Fine notification ###########################################

    ############################### ICP fine notification (outside the class) ###############################

# NOTIFY_USER = ["HR Manager", "HR User"]

# def get_hr_emails():
# 	users = frappe.get_all(
# 		"Has Role",
# 		filters={"role": ["in", NOTIFY_USER], "parenttype": "User"},
# 		pluck="parent",
# 	)
# 	if not users:
# 		return []

# 	emails = frappe.get_all(
# 		"User",
# 		filters={
# 			"name": ["in", list(set(users))],
# 			"enabled": 1,
# 			"user_type": "System User",
# 			"email": ["is", "set"],
# 		},
# 		pluck="email",
# 	)
# 	return list(set(emails))


# def get_icp_due_date(cancelled_date, skill_type):
#     cancelled = getdate(cancelled_date)

#     if skill_type == "Skilled":
#         return add_months(cancelled, 3)  # 3 months after cancellation

#     if skill_type == "Unskilled":
#         return add_days(cancelled, 28)  # 28 days after cancellation

#     return None


# def send_alert(docname, title, body):

#     recipients = get_hr_emails()

#     if not recipients:
#         frappe.throw("No enabled users found with the HR role.")

#     # System notification (bell icon)
#     frappe.get_doc({
#         "doctype": "Notification Log",
#         "subject": title,
#         "for_user": recipients,
#         "type": "Alert",
#         "document_type": "Visa Processing",
#         "document_name": docname,
#         "email_content": body,
#     }).insert(ignore_permissions=True)

#     # Email
#     frappe.sendmail(
#         recipients=recipients,
#         subject=title,
#         message=body,
#         now=True
#     )


# def send_icp_fine_notifications():
#     """Daily alert after the ICP grace period ends, until status change is Approved."""
#     rows = frappe.get_all(
#         "Visa Processing",
#         filters={
#             "visa_cancelled_date": ["is", "set"],
#             "skill_type": ["is", "set"],
#         },
#         fields=["name", "candidate_name", "skill_type",
#                 "visa_cancelled_date", "change_status_approval"],
#     )

#     for r in rows:
#         # Stop once approved
#         if r.change_status_approval == "Approved":
#             continue

#         due = get_icp_due_date(r.visa_cancelled_date, r.skill_type)

#         # Not due yet
#         if not due or due > getdate(today()):
#             continue

#         title = "ICP Fine Alert: {0}".format(r.candidate_name or r.name)

#         body = """
#             <p>The ICP grace period has ended for this visa and the status change is not approved yet:</p>
#             <ul>
#                 <li><b>Visa Processing:</b> {0}</li>
#                 <li><b>Candidate:</b> {1}</li>
#                 <li><b>Skill Type:</b> {2}</li>
#                 <li><b>Visa Cancelled On:</b> {3}</li>
#                 <li><b>Grace Period Ended On:</b> {4}</li>
#             </ul>
#             <p>Please take action to avoid ICP fines.</p>
#         """.format(r.name, r.candidate_name or "", r.skill_type,
#                    r.visa_cancelled_date, due)

#         send_alert(r.name, title, body)

#     frappe.db.commit()



NOTIFY_USER = ["HR Manager", "HR User"]

# def get_hr_emails():
# 	# users = frappe.get_all(
# 	# 	"Has Role",
# 	# 	filters={"role": ["in", NOTIFY_USER], "parenttype": "User"},
# 	# 	pluck="parent",
# 	# )
# 	# if not users:
# 	# 	return []

#     users = frappe.get_all(
# 		"Has Role",
# 		filters={"role": ["in", NOTIFY_USER], "parenttype": "User"},
# 		pluck="parent",
# 	)
# 	users = [u for u in users if u not in ("Administrator", "Guest")]  # add this
# 	if not users:
# 		return []

# 	emails = frappe.get_all(
# 		"User",
# 		filters={
# 			"name": ["in", list(set(users))],
# 			"enabled": 1,
# 			"user_type": "System User",
# 			"email": ["is", "set"],
# 		},
# 		pluck="email",
# 	)
# 	return list(set(emails))

def get_hr_emails():
    users = frappe.get_all(
        "Has Role",
        filters={"role": ["in", NOTIFY_USER], "parenttype": "User"},
        pluck="parent",
    )
    users = [u for u in set(users) if u not in ("Administrator", "Guest")]
    if not users:
        return []

    emails = frappe.get_all(
        "User",
        filters={
            "name": ["in", users],
            "enabled": 1,
            "user_type": "System User",
            "email": ["is", "set"],
        },
        pluck="email",
    )
    return list(set(emails))


# Start the daily ICP alert this many days before icp_fine_start_date
ICP_ALERT_DAYS_BEFORE = 6

# Change Status Approval values that stop the alert
ICP_STOP_STATUSES = ["Approved"]


def send_alert(docname, title, body):
    recipients = get_hr_emails()
    if not recipients:
        return  # never throw inside a scheduled job

    # System notification (bell icon), one per user
    for user in recipients:
        frappe.get_doc({
            "doctype": "Notification Log",
            "subject": title,
            "for_user": user,
            "type": "Alert",
            "document_type": "Visa Processing",
            "document_name": docname,
            "email_content": body,
        }).insert(ignore_permissions=True)

    # Email
    frappe.sendmail(
        recipients=recipients,
        subject=title,
        message=body,
        now=True,
    )


def send_icp_fine_notifications(on_date=None):
    """Daily alert to HR from 6 days before icp_fine_start_date,
    until Change Status Approval is Approved. on_date is only for testing."""
    today_date = getdate(on_date or today())

    rows = frappe.get_all(
        "Visa Processing",
        filters={"icp_fine_start_date": ["is", "set"]},
        fields=["name", "candidate_name", "icp_fine_start_date", "change_status_approval"],
    )

    for r in rows:
        # Stop once approved
        if r.change_status_approval in ICP_STOP_STATUSES:
            continue

        fine_start = getdate(r.icp_fine_start_date)
        alert_start = add_days(fine_start, -ICP_ALERT_DAYS_BEFORE)

        # Too early
        if today_date < alert_start:
            continue

        days_left = (fine_start - today_date).days

        if days_left > 0:
            status_line = "The ICP fine starts in <b>{0} day(s)</b>".format(days_left)
        elif days_left == 0:
            status_line = "The ICP fine starts <b>today</b>"
        else:
            status_line = "The ICP fine started <b>{0} day(s) ago</b>".format(-days_left)

        title = "ICP Fine Alert: {0}".format(r.candidate_name or r.name)

        body = """
            <p>{0} and the status change is not approved yet:</p>
            <ul>
                <li><b>Visa Processing:</b> {1}</li>
                <li><b>Candidate:</b> {2}</li>
                <li><b>ICP Fine Start Date:</b> {3}</li>
                <li><b>Change Status Approval:</b> {4}</li>
            </ul>
            <p>Please take action to avoid ICP fines.</p>
        """.format(status_line, r.name, r.candidate_name or "",
                   fine_start, r.change_status_approval or "Not set")

        try:
            send_alert(r.name, title, body)
        except Exception:
            # one failed record must not stop the others
            frappe.log_error(frappe.get_traceback(), "ICP fine alert failed: {0}".format(r.name))


# Start the daily alert this many days after change_status_approval_date
MEDICAL_ALERT_START_AFTER_DAYS = 1


def send_medical_insurance_fine_notifications(on_date=None):
    """Daily alert to HR from the day after change_status_approval_date,
    until the medical_insurance date is set. on_date is only for testing."""
    today_date = getdate(on_date or today())

    rows = frappe.get_all(
        "Visa Processing",
        filters={"change_status_approval_date": ["is", "set"]},
        fields=["name", "candidate_name", "change_status_approval_date",
                "medical_insurance"],
    )

    for r in rows:
        # Stop once the medical insurance date is set
        if r.medical_insurance:
            continue

        approved_on = getdate(r.change_status_approval_date)
        alert_start = add_days(approved_on, MEDICAL_ALERT_START_AFTER_DAYS)

        # Too early
        if today_date < alert_start:
            continue

        days_since = (today_date - approved_on).days

        title = "Medical Insurance Alert: {0}".format(r.candidate_name or r.name)

        body = """
            <p>The status change was approved and the medical insurance date is not entered yet:</p>
            <ul>
                <li><b>Visa Processing:</b> {0}</li>
                <li><b>Candidate:</b> {1}</li>
                <li><b>Status Change Approved On:</b> {2}</li>
                <li><b>Days Since Approval:</b> {3}</li>
            </ul>
            <p>Please complete the medical insurance and enter its issuance date to avoid a fine.</p>
        """.format(r.name, r.candidate_name or "", approved_on, days_since)

        try:
            send_alert(r.name, title, body)
        except Exception:
            # one failed record must not stop the others
            frappe.log_error(frappe.get_traceback(), "Medical insurance alert failed: {0}".format(r.name))

# def send_medical_insurance_fine_notifications():
#     """Daily alert from the 11th day after the status change approval date,
#     until medical_insurance is Yes."""
#     rows = frappe.get_all(
#         "Visa Processing",
#         filters={"change_status_approval_date": ["is", "set"]},
#         fields=["name", "candidate_name", "change_status_approval_date",
#                 "medical_insurance"],
#     )

#     for r in rows:
#         # Stop once medical insurance is done
#         if r.medical_insurance == "Yes":
#             continue

#         due = add_days(getdate(r.change_status_approval_date), 11)

#         # Not due yet
#         if due > getdate(today()):
#             continue

#         days_overdue = (getdate(today()) - due).days

#         title = "Medical Insurance Fine Alert: {0}".format(r.candidate_name or r.name)

#         body = """
#             <p>The 11-day period after the status change approval has ended and the medical insurance is not completed:</p>
#             <ul>
#                 <li><b>Visa Processing:</b> {0}</li>
#                 <li><b>Candidate:</b> {1}</li>
#                 <li><b>Status Change Approved On:</b> {2}</li>
#                 <li><b>Medical Insurance Fine Date:</b> {3}</li>
#                 <li><b>Days Past Fine Date:</b> {4}</li>
#             </ul>
#             <p>Please complete the medical insurance to avoid a fine.</p>
#         """.format(r.name, r.candidate_name or "",
#                    r.change_status_approval_date, due, days_overdue)

#         send_alert(r.name, title, body)

#     frappe.db.commit()


############################ sent to operations ###############################################



DEPARTMENT_ROLE_MAP = {
    "Rental Onshore": "Rental Onshore",
    "Rental Offshore": "Rental Offshore",
    "Tankering": "Tankering",
    "Solid Waste": "Solid Waste",
    "Pest Control": "Pest Control",
}
 
# Names used in the Certificates table (Certification Name column)
PASSPORT_CERT_NAME = "Passport"
CHANGE_STATUS_CERT_NAME = "Change Status"
DRIVING_LICENSE = "Driving License"
PASSPORT_BACKSIDE = "Passport Backside"
# RESIDENCE_PERMIT= "Residence Permit",
# EMP_INFORMATION_TWP= "EMP Information TWP"
 
 
def get_role_emails(role):
    """Emails of all enabled users who have the given role."""
    users = frappe.get_all(
        "Has Role",
        filters={"role": role, "parenttype": "User"},
        pluck="parent",
    )
    users = [u for u in set(users) if u not in ("Administrator", "Guest")]
    if not users:
        return []
 
    return frappe.get_all(
        "User",
        filters={"name": ["in", users], "enabled": 1},
        pluck="email",
    )
 
 
def get_cert_row(doc, cert_name):
    """Find a row in the Certificates table by Certification Name."""
    for row in doc.certificates:
        if (row.get("certification_name") or "").strip().lower() == cert_name.lower():
            return row
    frappe.throw("No '{0}' row found in the Certificates table.".format(cert_name))
 
 
# def get_row_attachment(row, label):
#     """Build a frappe.sendmail attachment dict from a certificates row."""
#     if not row.get("attachment"):
#         frappe.throw("The '{0}' row has no attachment.".format(label))
 
#     file_doc = frappe.get_doc("File", {"file_url": row.attachment})
#     return {
#         "fname": file_doc.file_name,
#         "fcontent": file_doc.get_content(),
#     }
 

def get_row_attachment(row, label):
    """Build a frappe.sendmail attachment dict from a certificates row."""
    file_url = row.get("attachment")
    if not file_url:
        frappe.throw("The '{0}' row has no attachment.".format(label))

    # Files stored in S3 by frappe_s3_attachment
    if "frappe_s3_attachment" in file_url:
        qs = parse_qs(urlparse(file_url).query)
        key = (qs.get("key") or [None])[0]
        if not key:
            frappe.throw("Could not read the S3 key of the '{0}' attachment.".format(label))
        fname = (qs.get("file_name") or [None])[0] or key.split("/")[-1]

        from frappe_s3_attachment.controller import S3Operations

        obj = S3Operations().read_file_from_s3(key)
        return {"fname": fname, "fcontent": obj["Body"].read()}

    # Normal local file
    file_doc = frappe.get_doc("File", {"file_url": file_url})
    return {
        "fname": file_doc.file_name,
        "fcontent": file_doc.get_content(),
    }
 
@frappe.whitelist()
def send_to_operations(docname):
    doc = frappe.get_doc("Visa Processing", docname)
    frappe.has_permission("Visa Processing", "write", doc, throw=True)
 
    if doc.change_status_approval != "Approved":
        frappe.throw("Change Status Approval must be Approved before sending.")
 
    # Block a second send
    if doc.get("sent_to_operations"):
        frappe.throw("The details were already sent to Operations.")
 
    # ---- Department -> Role -> Recipients ----
    department = doc.get("operation_departments")
    if not department:
        frappe.throw("Department is not set on this Visa Processing record.")
 
    role = DEPARTMENT_ROLE_MAP.get(department)
    if not role:
        frappe.throw("No role is mapped for department {0}.".format(department))
 
    recipients = get_role_emails(role)
    if not recipients:
        frappe.throw("No enabled users found with the role {0}.".format(role))
 
    # ---- Job Applicant details ----
    applicant = frappe.db.get_value(
        "Job Applicant",
        doc.job_applicant,
        ["phone_number", "designation"],
        as_dict=True,
    ) or {}
 
    contact_no = applicant.get("phone_number") or ""
    designation = doc.get("designation") or applicant.get("designation") or ""
 
    # ---- Attachments from the Certificates table ----
    passport_row = get_cert_row(doc, PASSPORT_CERT_NAME)
    change_status_row = get_cert_row(doc, CHANGE_STATUS_CERT_NAME)
    driving_license_row = get_cert_row(doc, DRIVING_LICENSE)
    passport_backside_row = get_cert_row(doc, PASSPORT_BACKSIDE)
    # emp_information_twp=get_cert_row(doc, EMP_INFORMATION_TWP)

 
    attachments = [
        get_row_attachment(passport_row, PASSPORT_CERT_NAME),
        get_row_attachment(change_status_row, CHANGE_STATUS_CERT_NAME),
        get_row_attachment(driving_license_row,DRIVING_LICENSE ),
        get_row_attachment(passport_backside_row,PASSPORT_BACKSIDE ),
        # get_row_attachment(emp_information_twp,EMP_INFORMATION_TWP ),


    ]
 
    frappe.sendmail(
        recipients=recipients,
        subject="Visa Approved: {0}".format(doc.candidate_name),
        message="""
            <p>Dear {0} Team,</p>
            <p>The status change has been approved for the following candidate:</p>
            <ul>
                <li><b>Name:</b> {1}</li>
                <li><b>Designation:</b> {2}</li>
                <li><b>Department:</b> {3}</li>
                <li><b>Contact No:</b> {4}</li>
                <li><b>Passport No:</b> {5}</li>
            </ul>
            <p>The passport copy and change status copy are attached.</p>
        """.format(
            department,
            doc.candidate_name,
            designation,
            department,
            contact_no,
            passport_row.get("reference_no") or "",
        ),
        attachments=attachments,
        reference_doctype="Visa Processing",
        reference_name=doc.name,
        now=True,
    )
 
    doc.db_set("sent_to_operations", 1)
    doc.add_comment(
        "Info",
        "Details sent to {0} role ({1} users)".format(role, len(recipients)),
    )
    return "sent"
 


# ---------------- Visa completion mail (PRO + department) ----------------

# Role name of the PRO users. Change to your exact role name.
PRO_ROLE = "PRO"

# Certification Name values in the Certificates table to attach.
# Matching ignores case and extra spaces. Change to your exact names.
COMPLETION_MAIL_CERTS = [
    "Passport No",
    "Residence Permit",
    "EID copy",
    "Medical Insurance",
    "Labour Card",
    "Picture",
]


def get_completion_attachments(doc):
    """Returns (attachments, missing). Missing files are skipped, not fatal."""
    attachments, missing = [], []

    for cert_name in COMPLETION_MAIL_CERTS:
        row = next(
            (
                r for r in (doc.certificates or [])
                if (r.get("certification_name") or "").strip().lower() == cert_name.lower()
                and r.get("attachment")
            ),
            None,
        )
        if not row:
            missing.append(cert_name)
            continue

        file_name = frappe.db.get_value("File", {"file_url": row.attachment}, "name")
        if not file_name:
            missing.append(cert_name)
            continue

        try:
            file_doc = frappe.get_doc("File", file_name)
            attachments.append({
                "fname": file_doc.file_name,
                "fcontent": file_doc.get_content(),
            })
        except Exception:
            frappe.log_error(frappe.get_traceback(), "Visa completion mail: cannot read " + cert_name)
            missing.append(cert_name)

    return attachments, missing


def send_visa_completed_mail(doc):
    """Visa completed: mail the PRO and the candidate's department."""
    department = doc.get("department")
    dept_role = DEPARTMENT_ROLE_MAP.get(department)

    recipients = set()
    if dept_role:
        recipients.update(get_role_emails(dept_role))
    recipients.update(get_role_emails(PRO_ROLE))
    recipients = sorted(e for e in recipients if e)

    if not recipients:
        frappe.msgprint("Visa completion mail not sent: no PRO or department users found.", indicator="orange")
        return

    attachments, missing = get_completion_attachments(doc)
    if missing:
        frappe.msgprint("Not attached (no file found): {0}".format(", ".join(missing)), indicator="orange")

    applicant = frappe.db.get_value(
        "Job Applicant", doc.job_applicant, ["phone_number", "designation"], as_dict=True
    ) or {}

    try:
        frappe.sendmail(
            recipients=recipients,
            subject="Visa Processing Completed: {0}".format(doc.candidate_name),
            message="""
                <p>Dear PRO and {0} Team,</p>
                <p>The visa processing has been <b>completed</b> for the following candidate:</p>
                <ul>
                    <li><b>Name:</b> {1}</li>
                    <li><b>Designation:</b> {2}</li>
                    <li><b>Department:</b> {3}</li>
                    <li><b>Contact No:</b> {4}</li>
                    <li><b>Visa Status:</b> {5}</li>
                </ul>
                <p>The documents are attached.</p>
            """.format(
                department or "",
                doc.candidate_name,
                doc.get("designation") or applicant.get("designation") or "",
                department or "",
                applicant.get("phone_number") or "",
                doc.get("visa_status") or "",
            ),
            attachments=attachments,
            reference_doctype="Visa Processing",
            reference_name=doc.name,
            now =True
        )
        doc.add_comment("Info", "Visa completion mail sent to PRO and {0}".format(department or "-"))
    except Exception:
        frappe.log_error(frappe.get_traceback(), "Visa completion mail failed")




# Statuses that stop the daily one-month alert
ONE_MONTH_ALERT_STOP_STATUSES = ["Approved", "Rejected"]


def send_visa_one_month_notifications():
    """Daily system notification to HR for every Visa Processing that is
    more than one month old and not yet Approved/Rejected."""
    recipients = get_hr_emails()
    if not recipients:
        return  # nothing to do; don't throw inside a scheduled job

    # Created on or before the same date one month ago
    cutoff = add_days(add_months(getdate(today()), -1), 1)

    rows = frappe.get_all(
        "Visa Processing",
        filters={
            "creation": ["<", cutoff],
            "status": ["not in", ONE_MONTH_ALERT_STOP_STATUSES],
        },
        fields=["name", "candidate_name", "creation", "status"],
    )

    for r in rows:
        days_open = (getdate(today()) - getdate(r.creation)).days

        title = "Visa Over One Month: {0}".format(r.candidate_name or r.name)
        body = """
            <p>This visa processing has been open for more than one month and is not completed yet:</p>
            <ul>
                <li><b>Visa Processing:</b> {0}</li>
                <li><b>Candidate:</b> {1}</li>
                <li><b>Created On:</b> {2}</li>
                <li><b>Days Open:</b> {3}</li>
                <li><b>Status:</b> {4}</li>
            </ul>
        """.format(r.name, r.candidate_name or "", getdate(r.creation),
                   days_open, r.status or "Not set")

        for user in recipients:
            frappe.get_doc({
                "doctype": "Notification Log",
                "subject": title,
                "for_user": user,
                "type": "Alert",
                "document_type": "Visa Processing",
                "document_name": r.name,
                "email_content": body,
            }).insert(ignore_permissions=True)

    frappe.db.commit()



def sync_from_visa_processing(doc, method=None):
    """Runs on every save of a Visa Processing record. Pushes its certificates
    into the Pre-Employment Training of the same Job Applicant, even if that
    training is already saved/approved."""
    if not doc.get("job_applicant"):
        return

    pet_name = frappe.db.get_value(
        "Pre-Employment Training",
        {"job_applicant": doc.job_applicant, "docstatus": ["!=", 2]},
        "name",
    )
    if not pet_name:
        return

    child_dt = frappe.get_meta("Pre-Employment Training").get_field("documents").options

    existing = {}
    for r in frappe.get_all(
        child_dt,
        filters={
            "parent": pet_name,
            "parenttype": "Pre-Employment Training",
            "parentfield": "documents",
        },
        fields=["name", "name1", "idx", "issued_date", "expiry_date", "attachment"],
    ):
        existing[(r.name1 or "").strip().lower()] = r

    next_idx = max([r.idx for r in existing.values()] or [0]) + 1

    # Visa Processing field -> Pre-Employment Training field
    field_map = {
        "date_of_issue": "issued_date",
        "date_of_expiry": "expiry_date",
        "attachment": "attachment",
    }

    changed = []
    for cert in doc.certificates:
        key = (cert.certification_name or "").strip().lower()
        if not key:
            continue

        values = {tgt: cert.get(src) for src, tgt in field_map.items() if cert.get(src)}
        row = existing.get(key)

        if row:
            # update only what is new or different, never overwrite with blanks
            updates = {k: v for k, v in values.items() if row.get(k) != v}
            if updates:
                frappe.db.set_value(child_dt, row.name, updates, update_modified=False)
                changed.append(cert.certification_name)
        else:
            frappe.get_doc({
                "doctype": child_dt,
                "parent": pet_name,
                "parenttype": "Pre-Employment Training",
                "parentfield": "documents",
                "idx": next_idx,
                "name1": cert.certification_name,
                **values,
            }).insert(ignore_permissions=True)
            next_idx += 1
            changed.append(cert.certification_name)

    if changed:
        pet = frappe.get_doc("Pre-Employment Training", pet_name)
        pet.add_comment(
            "Info",
            "Synced from Visa Processing {0}: {1}".format(doc.name, ", ".join(changed)),
        )
        pet.notify_update()  # refreshes the form if someone has it open





# ---------------- Certificate expiry reminders ----------------

# Certification Name values that count as a passport (matched ignoring case)
CERT_EXPIRY_PASSPORT_NAMES = ["passport"]

# Passport: first reminder this many months before expiry, then monthly
CERT_EXPIRY_PASSPORT_MONTHS = 6
# All other certificates: first reminder this many months before expiry
CERT_EXPIRY_OTHER_MONTHS = 1

# Reminders stop this many days AFTER the expiry date (0 = last mail on the expiry day)
CERT_EXPIRY_STOP_AFTER_DAYS = 0
CERT_EXPIRY_ROLES = ["HR User"]
# Visa Processing records with these statuses get no reminders
CERT_EXPIRY_SKIP_STATUSES = ["Rejected"]


def get_cert_reminder_dates(expiry, is_passport):
    """Every date on which a reminder is sent for one certificate."""
    expiry = getdate(expiry)
    dates = set()

    months = CERT_EXPIRY_PASSPORT_MONTHS if is_passport else CERT_EXPIRY_OTHER_MONTHS
    for m in range(months, 0, -1):
        dates.add(add_months(expiry, -m))      # monthly marks

    dates.add(add_days(expiry, -15))           # 15 days before
    for d in range(0, 8):
        dates.add(add_days(expiry, -d))        # daily in the last 7 days + expiry day
    for d in range(1, CERT_EXPIRY_STOP_AFTER_DAYS + 1):
        dates.add(add_days(expiry, d))         # optional days after expiry

    return dates


def send_certificate_expiry_notifications(on_date=None):
    """Daily: tell HR which certificates in the Certificates table are about to expire.
    on_date is only for testing, e.g. '2027-03-01'."""
    recipients = sorted({e for role in CERT_EXPIRY_ROLES for e in get_role_emails(role) if e})
    # recipients = get_hr_emails()
    if not recipients:
        return  # never throw inside a scheduled job

    today_date = getdate(on_date or today())

    # Only look at rows that can possibly be due today
    window_start = add_days(today_date, -CERT_EXPIRY_STOP_AFTER_DAYS)
    window_end = add_months(today_date, max(CERT_EXPIRY_PASSPORT_MONTHS, CERT_EXPIRY_OTHER_MONTHS))

    rows = frappe.get_all(
        "Employee cdt",
        filters={
            "parenttype": "Visa Processing",
            "parentfield": "certificates",
            "date_of_expiry": ["between", [str(window_start), str(window_end)]],
        },
        fields=["parent", "certification_name", "reference_no", "date_of_expiry"],
        order_by="date_of_expiry asc",
        parent_doctype="Visa Processing",
    )
    if not rows:
        return

    parents = {
        p.name: p
        for p in frappe.get_all(
            "Visa Processing",
            filters={"name": ["in", list({r.parent for r in rows})]},
            fields=["name", "candidate_name", "status"],
        )
    }

    # Keep only the certificates that have a reminder due today, grouped by record
    grouped = {}
    for r in rows:
        p = parents.get(r.parent)
        if not p or p.status in CERT_EXPIRY_SKIP_STATUSES:
            continue

        is_passport = (r.certification_name or "").strip().lower() in CERT_EXPIRY_PASSPORT_NAMES
        if today_date not in get_cert_reminder_dates(r.date_of_expiry, is_passport):
            continue

        r["days_left"] = (getdate(r.date_of_expiry) - today_date).days
        grouped.setdefault(r.parent, []).append(r)

    if not grouped:
        return

    esc = frappe.utils.escape_html

    def when(days):
        if days == 0:
            return "today"
        if days > 0:
            return "in {0} day(s)".format(days)
        return "expired {0} day(s) ago".format(-days)

    digest_rows = []

    for name, certs in grouped.items():
        candidate = parents[name].candidate_name or name

        items = "".join(
            "<li><b>{0}</b>{1} - expires {2} ({3})</li>".format(
                esc(c.certification_name or ""),
                " ({0})".format(esc(c.reference_no)) if c.reference_no else "",
                getdate(c.date_of_expiry),
                when(c.days_left),
            )
            for c in certs
        )
        body = """
            <p>The following certificates are about to expire:</p>
            <ul>
                <li><b>Visa Processing:</b> {0}</li>
                <li><b>Candidate:</b> {1}</li>
            </ul>
            <ul>{2}</ul>
            <p>Please arrange the renewal.</p>
        """.format(esc(name), esc(candidate), items)

        title = "Certificate Expiry: {0} - {1}".format(
            candidate, ", ".join(c.certification_name or "" for c in certs)
        )

        # Bell notification, one per HR user
        for user in recipients:
            frappe.get_doc({
                "doctype": "Notification Log",
                "subject": title,
                "for_user": user,
                "type": "Alert",
                "document_type": "Visa Processing",
                "document_name": name,
                "email_content": body,
            }).insert(ignore_permissions=True)

        for c in certs:
            digest_rows.append(
                "<tr><td><a href='{0}'>{1}</a></td><td>{2}</td><td>{3}</td><td>{4}</td><td>{5}</td></tr>".format(
                    frappe.utils.get_url_to_form("Visa Processing", name),
                    esc(name),
                    esc(candidate),
                    esc(c.certification_name or ""),
                    getdate(c.date_of_expiry),
                    when(c.days_left),
                )
            )

    # One email with everything that is due today
    message = """
        <p>The following certificates are about to expire:</p>
        <table border="1" cellpadding="6" cellspacing="0" style="border-collapse:collapse">
            <tr><th>Visa Processing</th><th>Candidate</th><th>Certificate</th><th>Expiry Date</th><th>Expires</th></tr>
            {0}
        </table>
        <p>Please arrange the renewals.</p>
    """.format("".join(digest_rows))

    frappe.sendmail(
        recipients=recipients,
        subject="Certificates Expiring: {0} item(s)".format(len(digest_rows)),
        message=message,
        now=True,
    )