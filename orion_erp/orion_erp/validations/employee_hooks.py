import frappe
from frappe import _
from frappe.utils import getdate

RESTRICTED_ROLE = "Own Employee Only"

# Only these requests are restricted. Link dropdown search, fetch-from and
# form loads are not in this list, so they keep working for every employee.


LIST_COMMANDS = {
    "frappe.desk.reportview.get",
    "frappe.desk.reportview.get_list",
    "frappe.desk.reportview.get_count",
    "frappe.desk.reportview.export_query",
    "frappe.desk.reportview.get_filter_dashboard_data",
    "frappe.desk.listview.get_group_by_count",
    "frappe.desk.query_report.run",
}



# Normalized lookup to keep user-friendly display names in messages
# REQUIRED_CERTS_DISPLAY = ["Passport no", "Emirates ID", "Residence Permit", "Work Permit"]
REQUIRED_CERTS_DISPLAY = ["Passport"]
REQUIRED_CERTS_MAP = {c.strip().lower(): c for c in REQUIRED_CERTS_DISPLAY}
REQUIRED_CERTS_NORMALIZED = set(REQUIRED_CERTS_MAP.keys())




def _normalize(s: str) -> str:
    return (s or "").strip().lower()


def validate_employee(doc, method):
    _validate_required_certificates(doc)
    _validate_leave_policy_for_gender(doc)
    _validate_leave_policy_change(doc)
    sync_existing_certificates(doc)
    create_air_ticket_entitlement_from_employee(doc)

def _validate_leave_policy_for_gender(doc):
    gender = getattr(doc, "gender", None)
    if not gender:
        return

    settings = frappe.get_single("Orion Settings")
    leave_policy_by_gender = getattr(settings, "leave_policy_by_gender", None)

    if not leave_policy_by_gender:
        frappe.throw(
            _("No Leave Policy by Gender configuration found in Orion Settings. Please configure leave policies for each gender before creating or updating employees."),
            title=_("Leave Policy Configuration Missing")
        )

    configured_genders = {row.gender for row in leave_policy_by_gender}
    if gender not in configured_genders:
        frappe.throw(
            _("No Leave Policy configured for gender '{0}' in Orion Settings. Please add a Leave Policy for this gender before creating or updating employees.").format(gender),
            title=_("Leave Policy Not Configured for Gender")
        )


def _validate_leave_policy_change(doc):
    if doc.is_new():
        return

    old_policy = frappe.db.get_value("Employee", doc.name, "custom_leave_policy")
    if old_policy == doc.custom_leave_policy:
        return

    any_lpa = frappe.db.get_value("Leave Policy Assignment", {
        "employee": doc.name,
        "docstatus": 1
    }, "name")

    if any_lpa:
        lpa_dates = frappe.db.get_value("Leave Policy Assignment", any_lpa, ["effective_from", "effective_to"], as_dict=True)
        frappe.throw(
            _("Leave Policy Assignment {0} already exists for {1} for the period {2} to {3}. Please cancel it before changing the leave policy.").format(
                frappe.utils.get_link_to_form("Leave Policy Assignment", any_lpa),
                frappe.bold(doc.employee_name or doc.name),
                frappe.bold(str(lpa_dates.effective_from)),
                frappe.bold(str(lpa_dates.effective_to))
            ),
            title=_("Existing Leave Policy Assignment Found")
        )


def _validate_required_certificates(doc):
    """
    Build a set of certification_name values from the child table and verify
    that it includes: Passport, Emirates ID, Residence Permit, Work Permit.
    """
    present = {
        _normalize(row.certification_name)
        for row in getattr(doc, "custom_certificates", [])
        if getattr(row, "certification_name", None)
    }

    missing_norm = [req for req in REQUIRED_CERTS_NORMALIZED if req not in present]
    if missing_norm:
        # Convert back to their display-cased names
        missing_display = [REQUIRED_CERTS_MAP[m] for m in missing_norm]
        frappe.throw(
            _("Missing required certificates: {0}").format(", ".join(missing_display)),
            title=_("Incomplete Certificates Error")
        )


def sync_existing_certificates(doc):
    for row in getattr(doc, "custom_certificates", []):
        existing = frappe.get_all(
            "Existing Certificates",
            filters={
                "employee": doc.name,
                "certificate_name": row.certification_name,
                "reference_no": row.reference_no
            },
            fields=["name", "date_of_expiry"]
        )

        if existing:
            existing_cert = existing[0]
            if str(existing_cert.date_of_expiry) != str(row.date_of_expiry):
                frappe.db.set_value("Existing Certificates", existing_cert.name, "date_of_expiry", row.date_of_expiry)
        else:
            frappe.get_doc({
                "doctype": "Existing Certificates",
                "employee": doc.name,
                "certificate_name": row.certification_name,
                "reference_no": row.reference_no,
                "date_of_issue": row.date_of_issue,
                "date_of_expiry": row.date_of_expiry,
                "row_name": row.name
            }).insert(ignore_permissions=True)

def create_air_ticket_entitlement_from_employee(doc, method=None):
    """
    On Employee validate:
      - Find latest submitted Job Offer where job_applicant == employee.job_applicant
      - Create & submit Air Ticket Entitlement for this employee
        * employee_onboarding_date  = employee.date_of_joining
        * ticket_amount             = job_offer.custom_air_ticket_entitlement_cash_amount
        * ticket_entitlement_duration = job_offer.custom_air_ticket_entitlement_duration
    """
    # Need a linked Job Applicant to resolve the Job Offer
    job_applicant = getattr(doc, "job_applicant", None)
    if not job_applicant:
        frappe.msgprint(
            _("Ticket entitlement not created as Job Applicant is not mapped."),
            alert=True,
            indicator="orange",
            title=_("Air Ticket Entitlement")
        )
        return

    # Prefer a submitted Job Offer; fall back to latest if none submitted
    job_offer = frappe.get_all(
        "Job Offer",
        filters={"job_applicant": job_applicant, "docstatus": 1},
        fields=["name", "custom_air_ticket_entitlement_cash_amount", "custom_air_ticket_entitlement_duration"],
        order_by="creation desc",
        limit=1,
    )
    if not job_offer:
        job_offer = frappe.get_all(
            "Job Offer",
            filters={"job_applicant": job_applicant},
            fields=["name", "custom_air_ticket_entitlement_cash_amount", "custom_air_ticket_entitlement_duration", "docstatus"],
            order_by="creation desc",
            limit=1,
        )
    if not job_offer:
        frappe.log_error(f"No Job Offer found for Employee {doc.name} (job_applicant={job_applicant})",
                         "Air Ticket Entitlement (Employee.validate)")
        return

    jo = job_offer[0]
    ticket_amount = jo.get("custom_air_ticket_entitlement_cash_amount")
    duration_value = jo.get("custom_air_ticket_entitlement_duration")

    # If neither value exists on Job Offer, skip quietly
    if ticket_amount is None and duration_value in (None, ""):
        return

    # Upsert entitlement: if one exists for this employee, silent return
    ent_name = frappe.db.get_value("Air Ticket Entitlement", {"employee": doc.name}, "name")
    if ent_name:
        return

    # Create new entitlement
    entitlement = frappe.get_doc({
        "doctype": "Air Ticket Entitlement",
        "employee": doc.name,
        "employee_onboarding_date": doc.date_of_joining,
        "ticket_amount": ticket_amount,
        "ticket_entitlement_duration": duration_value,
    })
    entitlement.insert(ignore_permissions=True)
    try:
        entitlement.submit()
    except Exception as e:
        frappe.log_error(f"Failed to submit Air Ticket Entitlement {entitlement.name}: {e}",
                         "Air Ticket Entitlement (Employee.validate)")


LEAVE_FULL_ACCESS = {"HR Manager", "HR User", "System Manager"}

LEAVE_USER_COLUMNS = [
    "owner", "leave_approver", "custom_employee_user_id",
    "custom_leave_approver_1", "custom_leave_approver_2",
    "custom_leave_approver_4", "custom_leave_approver_5",
]

EMPLOYEE_FULL_ACCESS = {"HR Manager", "HR User"}

# Keeps the employee dropdown in link fields open to everyone
LINK_SEARCH_CMDS = {"frappe.desk.search.search_link"}


def leave_query(user=None, doctype=None):
    """Leave Application list: HR sees all, others see their own or ones they approve."""
    user = user or frappe.session.user
    if user == "Administrator" or LEAVE_FULL_ACCESS & set(frappe.get_roles(user)):
        return ""
    u = frappe.db.escape(user)
    t = "`tabLeave Application`"
    conds = [f"{t}.{c} = {u}" for c in LEAVE_USER_COLUMNS]
    conds.append(f"{t}.employee in (select name from `tabEmployee` where user_id = {u})")
    return "(" + " or ".join(conds) + ")"


def leave_has_permission(doc, ptype=None, user=None):
    """Opening a single Leave Application."""
    user = user or frappe.session.user
    if ptype == "create" or user == "Administrator" or LEAVE_FULL_ACCESS & set(frappe.get_roles(user)):
        return True
    own = frappe.db.get_value("Employee", {"user_id": user}, "name")
    users = [doc.get(c) for c in LEAVE_USER_COLUMNS if doc.get(c)]
    return bool(user in users or (own and doc.employee == own))


def employee_query(user=None, doctype=None):
    """Employee list and reports: HR sees all, everyone else only themselves."""
    user = user or frappe.session.user
    if user == "Administrator" or EMPLOYEE_FULL_ACCESS & set(frappe.get_roles(user)):
        return ""
    if frappe.form_dict.get("cmd") in LINK_SEARCH_CMDS:
        return ""
    return f"`tabEmployee`.user_id = {frappe.db.escape(user)}"


def employee_has_permission(doc, ptype=None, user=None):
    """Opening a single Employee record."""
    user = user or frappe.session.user
    if ptype == "select":
        return True
    if user == "Administrator" or EMPLOYEE_FULL_ACCESS & set(frappe.get_roles(user)):
        return True
    return doc.user_id == user



    
# FULL_ACCESS = {"HR Manager", "HR User", "System Manager"}

# def leave_query(user=None):
#     user = user or frappe.session.user
#     if FULL_ACCESS & set(frappe.get_roles(user)):
#         return ""
#     u = frappe.db.escape(user)
#     t = "`tabLeave Application`"
#     return (f"({t}.owner = {u} or {t}.leave_approver = {u} or "
#             f"{t}.employee in (select name from `tabEmployee` where user_id = {u}))")

# def leave_has_permission(doc, ptype=None, user=None):
#     user = user or frappe.session.user
#     if ptype == "create" or FULL_ACCESS & set(frappe.get_roles(user)):
#         return True
#     own = frappe.db.get_value("Employee", {"user_id": user}, "name")
#     return bool(user in (doc.owner, doc.leave_approver) or (own and doc.employee == own))
 

def set_links(doc, method=None):
    # Job Applicant may have been saved in the "source of hiring" field
    if not doc.job_applicant:
        source = (doc.get("custom_source_of_the_hiring") or "").strip()
        if source and frappe.db.exists("Job Applicant", source):
            doc.job_applicant = source

    if not doc.job_applicant:
        return

    if not doc.get("custom_job_offer"):
        doc.custom_job_offer = _latest_record(
            "Job Offer", "job_applicant", doc.job_applicant)

    if not doc.get("custom_visa_processing"):
        visa = _latest_record(
            "Visa Processing", "job_applicant", doc.job_applicant)

        # fallback: Visa Processing linked through the Job Offer
        if not visa and doc.custom_job_offer:
            for df in frappe.get_meta("Visa Processing").get_link_fields():
                if df.options == "Job Offer":
                    visa = _latest_record(
                        "Visa Processing", df.fieldname, doc.custom_job_offer)
                    break

        doc.custom_visa_processing = visa

    # fills the "Fetch From" fields
    doc._validate_links()


def _latest_record(doctype, fieldname, value):
    names = frappe.get_all(
        doctype,
        filters={fieldname: value, "docstatus": ["!=", 2]},
        order_by="docstatus desc, creation desc",
        limit=1,
        pluck="name",
    )
    return names[0] if names else None



ALLOWED_ROLE = "HR Manager"


def has_salary_slip(employee):
    # draft or submitted; cancelled slips don't count
    return bool(frappe.db.exists("Salary Slip", {
        "employee": employee, "docstatus": ["<", 2]}))


def validate_date_of_joining(doc, method=None):
    old = doc.get_doc_before_save()
    if not old or not old.date_of_joining:
        return
    if (doc.date_of_joining
            and getdate(old.date_of_joining) == getdate(doc.date_of_joining)):
        return

    if has_salary_slip(doc.name):
        frappe.throw(_("Date of Joining cannot be changed because a Salary Slip exists."))
    if ALLOWED_ROLE not in frappe.get_roles():
        frappe.throw(_("Only {0} can change Date of Joining.").format(ALLOWED_ROLE))


@frappe.whitelist()
def can_edit_date_of_joining(employee):
    frappe.has_permission("Employee", "read", employee, throw=True)
    return ALLOWED_ROLE in frappe.get_roles() and not has_salary_slip(employee)