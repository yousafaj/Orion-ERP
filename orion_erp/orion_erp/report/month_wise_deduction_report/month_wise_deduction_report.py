# Copyright (c) 2026, osama.ahmed@deliverydevs.com and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.utils import flt

MONTHS = [
	"January", "February", "March", "April", "May", "June",
	"July", "August", "September", "October", "November", "December",
]


def execute(filters=None):
	filters = frappe._dict(filters or {})

	if filters.month not in MONTHS:
		frappe.throw(_("Please select a month"))
	if not filters.year:
		frappe.throw(_("Please select a year"))

	data = get_data(filters)
	return get_columns(), data, None, None, get_summary(data)


def get_columns():
	return [
		{"label": _("Employee"), "fieldname": "employee", "fieldtype": "Link", "options": "Employee", "width": 130},
		{"label": _("Employee Name"), "fieldname": "employee_name", "fieldtype": "Data", "width": 220},
		{"label": _("Company"), "fieldname": "company", "fieldtype": "Link", "options": "Company", "width": 230},
		{"label": _("Department"), "fieldname": "department", "fieldtype": "Link", "options": "Department", "width": 170},
		{"label": _("Payroll Date"), "fieldname": "payroll_date", "fieldtype": "Date", "width": 110},
		{"label": _("Component"), "fieldname": "salary_component", "fieldtype": "Link", "options": "Salary Component", "width": 150},
		{"label": _("Type"), "fieldname": "type", "fieldtype": "Data", "width": 90},
		{"label": _("Amount"), "fieldname": "amount", "fieldtype": "Currency", "width": 120},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 110},
		{"label": _("Additional Salary"), "fieldname": "additional_salary", "fieldtype": "Link", "options": "Additional Salary", "width": 170},
	]


def get_data(filters):
	conditions = [
		"MONTH(d.payroll_date) = %(month_no)s",
		"YEAR(d.payroll_date) = %(year)s",
	]
	values = {
		"month_no": MONTHS.index(filters.month) + 1,
		"year": int(filters.year),
	}

	for field, column in (
		("company", "ed.company"),
		("department", "ed.department"),
		("employee", "ed.employee"),
		("type", "sc.type"),
	):
		if filters.get(field):
			conditions.append(f"{column} = %({field})s")
			values[field] = filters.get(field)

	rows = frappe.db.sql(
		f"""
		SELECT
			ed.employee,
			ed.employee_name,
			ed.company,
			ed.department,
			d.payroll_date,
			d.salary_component,
			sc.type,
			d.amount,
			d.additional_salary,
			CASE
				WHEN EXISTS (
					SELECT 1 FROM `tabSalary Detail` sd
					WHERE sd.additional_salary = d.additional_salary
						AND sd.parenttype = 'Salary Slip'
						AND sd.docstatus = 1
				) THEN 'Deducted'
				WHEN a.docstatus = 2 THEN 'Cancelled'
				ELSE 'Pending'
			END AS status
		FROM `tabEmployee Deductions` ed
		JOIN `tabDeduction Addition details` d ON d.parent = ed.name
		LEFT JOIN `tabAdditional Salary` a ON a.name = d.additional_salary
		LEFT JOIN `tabSalary Component` sc ON sc.name = d.salary_component
		WHERE {" AND ".join(conditions)}
		ORDER BY ed.company, ed.department, ed.employee_name, d.payroll_date
		""",
		values,
		as_dict=True,
	)

	if filters.get("status"):
		rows = [r for r in rows if r.status == filters.status]

	return rows


def get_summary(data):
	def total(status=None):
		return sum(flt(r.amount) for r in data if status is None or r.status == status)

	return [
		{"value": total(), "label": _("Total"), "datatype": "Currency", "indicator": "blue"},
		{"value": total("Deducted"), "label": _("Deducted"), "datatype": "Currency", "indicator": "green"},
		{"value": total("Pending"), "label": _("Pending"), "datatype": "Currency", "indicator": "orange"},
		{"value": len({r.employee for r in data}), "label": _("Employees"), "datatype": "Int", "indicator": "gray"},
	]