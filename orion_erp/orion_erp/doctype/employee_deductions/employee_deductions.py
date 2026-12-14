import frappe
from frappe.model.document import Document


class EmployeeDeductions(Document):
    # begin: auto-generated types
    # This code is auto-generated. Do not modify anything in this block.

    from typing import TYPE_CHECKING

    if TYPE_CHECKING:
        from frappe.types import DF
        from orion_erp.orion_erp.doctype.deduction_addition_details.deduction_addition_details import DeductionAdditiondetails

        company: DF.Link
        deduction_details: DF.Table[DeductionAdditiondetails]
        department: DF.Link | None
        employee: DF.Link
        employee_name: DF.Data | None
        paid_amount: DF.Data | None
        remaining_balance: DF.Data | None
    # end: auto-generated types


    def update_totals(self):
        groups = {}
        paid = 0
        for row in self.deduction_details:
            key = row.fine_no or f"{row.salary_component}|{row.fine_total}"
            g = groups.setdefault(key, {"total": frappe.utils.flt(row.fine_total), "sum": 0})
            g["sum"] += frappe.utils.flt(row.amount)
            if row.additional_salary and is_deducted(row.additional_salary):
                paid += frappe.utils.flt(row.amount)

        total = sum((g["total"] or g["sum"]) for g in groups.values())

        self.paid_amount = paid
        self.remaining_balance = frappe.utils.flt(total - paid, 2)
        frappe.db.set_value(
            "Employee Deductions", self.name,
            {
                "paid_amount": self.paid_amount,
                "remaining_balance": self.remaining_balance,
            },
            update_modified=False,
        )

    def validate(self):
        # one document per employee
        if self.is_new() and frappe.db.exists("Employee Deductions", {"employee": self.employee}):
            frappe.throw(f"A deduction document already exists for {self.employee}. Open it and add rows there.")

        old = self.get_doc_before_save()
        old_rows = {r.name: r for r in old.deduction_details} if old else {}
        current = {r.name for r in self.deduction_details}

        for row in self.deduction_details:
            if frappe.utils.flt(row.amount) <= 0:
                frappe.throw(f"Row {row.idx}: Amount must be more than zero")

        for name, r in old_rows.items():
            if name not in current and r.additional_salary and is_deducted(r.additional_salary):
                frappe.throw(f"Row {r.idx} is already deducted in a salary slip and cannot be removed")

        for row in self.deduction_details:
            prev = old_rows.get(row.name)
            if prev and prev.additional_salary and is_deducted(prev.additional_salary):
                if (frappe.utils.flt(prev.amount) != frappe.utils.flt(row.amount)
                        or str(prev.payroll_date) != str(row.payroll_date)
                        or prev.salary_component != row.salary_component):
                    frappe.throw(f"Row {row.idx} is already deducted in a salary slip and cannot be changed")

    def on_update(self):
        old = self.get_doc_before_save()
        current = {r.name for r in self.deduction_details}

        if old:
            for r in old.deduction_details:
                if r.name not in current and r.additional_salary:
                    cancel_additional_salary(r.additional_salary)

        linked = {r.additional_salary for r in self.deduction_details if r.additional_salary}

        for row in self.deduction_details:
            if row.additional_salary:
                add = frappe.db.get_value(
                    "Additional Salary", row.additional_salary,
                    ["amount", "payroll_date", "salary_component", "docstatus"], as_dict=True,
                )
                same = (
                    add
                    and add.docstatus == 1
                    and frappe.utils.flt(add.amount) == frappe.utils.flt(row.amount)
                    and str(add.payroll_date) == str(row.payroll_date)
                    and add.salary_component == row.salary_component
                )
                if same:
                    continue
                cancel_additional_salary(row.additional_salary)

            # reuse a matching record if one already exists, so duplicates are never created
            existing = frappe.get_all(
                "Additional Salary",
                filters={
                    "employee": self.employee,
                    "salary_component": row.salary_component,
                    "payroll_date": row.payroll_date,
                    "amount": row.amount,
                    "docstatus": 1,
                    "name": ["not in", list(linked) or [""]],
                },
                pluck="name",
                limit=1,
            )
            if existing:
                name = existing[0]
            else:
                add = frappe.get_doc({
                    "doctype": "Additional Salary",
                    "employee": self.employee,
                    "company": self.company,
                    "salary_component": row.salary_component,
                    "amount": row.amount,
                    "payroll_date": row.payroll_date,
                    "overwrite_salary_structure_amount": 0,
                })
                add.insert()
                add.submit()
                name = add.name

            linked.add(name)
            row.additional_salary = name  # keeps the value in the document sent back to the form
            frappe.db.set_value(
                "Deduction Addition details", row.name, "additional_salary", name,
                update_modified=False,
            )

        self.update_totals()


def is_deducted(additional_salary):
    return frappe.db.exists(
        "Salary Detail",
        {"additional_salary": additional_salary, "parenttype": "Salary Slip", "docstatus": 1},
    )


def cancel_additional_salary(name):
    if not frappe.db.exists("Additional Salary", name):
        return
    if is_deducted(name):
        frappe.throw(f"{name} is already deducted in a salary slip and cannot be cancelled")
    doc = frappe.get_doc("Additional Salary", name)
    if doc.docstatus == 1:
        doc.cancel()


@frappe.whitelist()
def get_deduction_status(names=None):
    names = frappe.parse_json(names or "[]")
    result = {}
    for n in names:
        docstatus = frappe.db.get_value("Additional Salary", n, "docstatus")
        if is_deducted(n):
            result[n] = "Deducted"
        elif docstatus == 2:
            result[n] = "Cancelled"
        else:
            result[n] = "Pending"
    return result

    