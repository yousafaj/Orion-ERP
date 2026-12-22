import frappe
from frappe import _
from frappe.utils import escape_html, today


def execute(filters=None):
    filters = frappe._dict(filters or {})
    return get_columns(), get_data(filters)


def get_columns():
    return [
        {"label": _("Employee"), "fieldname": "employee", "fieldtype": "Data", "width": 130},
        {"label": _("Employee Name"), "fieldname": "employee_name", "fieldtype": "Data", "width": 220},
        {"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 200},
        {"label": _("Department"), "fieldname": "department", "fieldtype": "Link", "options": "Department", "width": 170},
        {"label": _("Designation"), "fieldname": "designation", "fieldtype": "Link", "options": "Designation", "width": 150},
        {"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 90},
        {"label": _("Applications"), "fieldname": "total_applications", "fieldtype": "Int", "width": 100},
        {"label": _("Approved"), "fieldname": "approved", "fieldtype": "Int", "width": 90},
        {"label": _("Pending"), "fieldname": "pending", "fieldtype": "Int", "width": 80},
        {"label": _("Rejected"), "fieldname": "rejected", "fieldtype": "Int", "width": 80},
        {"label": _("Days Taken"), "fieldname": "days_taken", "fieldtype": "Float", "width": 100},
    ]


def get_data(filters):
    emp_filters = {}
    for f in ("status", "company", "department", "employee"):
        if filters.get(f):
            emp_filters[f] = filters.get(f)

    # get_list applies your Employee permission rules (HR sees all, others only themselves)
    employees = frappe.get_list(
        "Employee",
        filters=emp_filters,
        fields=["name as employee", "employee_name", "company", "department", "designation", "status"],
        order_by="employee_name asc",
        limit_page_length=0,
    )
    if not employees:
        return []

    conds = "employee in %(names)s"
    values = {"names": [e.employee for e in employees]}
    if filters.get("from_date"):
        conds += " and to_date >= %(from_date)s"
        values["from_date"] = filters.from_date
    if filters.get("to_date"):
        conds += " and from_date <= %(to_date)s"
        values["to_date"] = filters.to_date

    rows = frappe.db.sql(
        f"""
        select employee,
            count(*) as total_applications,
            sum(case when status = 'Approved' and docstatus = 1 then 1 else 0 end) as approved,
            sum(case when status = 'Open' and docstatus = 0 then 1 else 0 end) as pending,
            sum(case when status = 'Rejected' then 1 else 0 end) as rejected,
            sum(case when status = 'Approved' and docstatus = 1 then total_leave_days else 0 end) as days_taken
        from `tabLeave Application`
        where docstatus < 2 and {conds}
        group by employee
        """,
        values,
        as_dict=True,
    )
    summary = {r.employee: r for r in rows}

    for e in employees:
        s = summary.get(e.employee) or {}
        e.total_applications = s.get("total_applications") or 0
        e.approved = s.get("approved") or 0
        e.pending = s.get("pending") or 0
        e.rejected = s.get("rejected") or 0
        e.days_taken = s.get("days_taken") or 0
    return employees


@frappe.whitelist()
def get_employee_leave_history(employee):
    """Everything shown in the popup for one employee."""
    # Uses your employee_has_permission hook: HR can open anyone, others only themselves
    if not frappe.has_permission("Employee", "read", employee):
        frappe.throw(_("Not permitted"), frappe.PermissionError)

    emp = frappe.db.get_value(
        "Employee", employee,
        ["name", "employee_name", "company", "department", "designation", "date_of_joining", "status"],
        as_dict=True,
    )

    applications = frappe.get_all(
        "Leave Application",
        filters={"employee": employee, "docstatus": ["<", 2]},
        fields=[
            "name", "leave_type", "from_date", "to_date", "total_leave_days", "half_day",
            "status", "posting_date", "leave_approver_name", "description", "docstatus",
        ],
        order_by="from_date desc",
        limit_page_length=0,
    )

    allocations = frappe.get_all(
        "Leave Allocation",
        filters={"employee": employee, "docstatus": 1},
        fields=["name", "leave_type", "from_date", "to_date", "new_leaves_allocated",
                "carry_forwarded_leaves_count", "total_leaves_allocated"],
        order_by="from_date desc",
        limit_page_length=0,
    )

    # Balance per leave type as of today (HRMS's own calculation)
    balances = []
    try:
        from hrms.hr.doctype.leave_application.leave_application import get_leave_details

        details = get_leave_details(employee, today()).get("leave_allocation", {})
        for leave_type, d in details.items():
            balances.append({
                "leave_type": leave_type,
                "total": d.get("total_leaves"),
                "taken": d.get("leaves_taken"),
                "pending": d.get("leaves_pending_approval"),
                "remaining": d.get("remaining_leaves"),
            })
    except Exception:
        frappe.log_error(title="Leave History: balance lookup failed")

    return {
        "employee": emp,
        "balances": balances,
        "allocations": allocations,
        "applications": applications,
    }