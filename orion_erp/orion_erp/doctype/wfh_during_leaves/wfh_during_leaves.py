import frappe
from frappe.model.document import Document
from frappe.utils import date_diff, flt


class WFHDuringLeaves(Document):
    def validate(self):
        if not all([self.employee, self.company, self.pay_type,
                    self.from_date, self.to_date]):
            frappe.throw("Employee, Company, Pay Type and both dates are required.")

        self.noof_days = date_diff(self.to_date, self.from_date) + 1
        if self.noof_days < 1:
            frappe.throw("To Date cannot be before From Date.")

        # if not frappe.db.exists("Leave Application", {
        #     "employee": self.employee,
        #     "leave_type": "Annual Leave",
        #     "status": "Approved",
        #     "docstatus": 1,
        #     "from_date": ["<=", self.from_date],
        #     "to_date": [">=", self.to_date],
        # }):
        #     frappe.throw("These dates are not within an approved Annual Leave.")

        if frappe.db.exists("WFH During Leaves", {
            "employee": self.employee,
            "docstatus": 1,
            "name": ["!=", self.name],
            "from_date": ["<=", self.to_date],
            "to_date": [">=", self.from_date],
        }):
            frappe.throw("These dates overlap another WFH entry.")

    def on_submit(self):
        labels = [
            "Base",
            "Food Allowance",
            "Nature of Work Allowance",
            "Site Allowance",
            "Other Allowance",
            "Salary Incentive",
            "Accomadation",   # spelled as on your form
        ]
        meta = frappe.get_meta("Salary Structure Assignment")
        fields = {f.label: f.fieldname for f in meta.fields if f.label in labels}

        missing = [label for label in labels if label not in fields]
        if missing:
            frappe.throw("Fields not found on Salary Structure Assignment: " + ", ".join(missing))

        assignment = frappe.get_all(
            "Salary Structure Assignment",
            filters={
                "employee": self.employee,
                "company": self.company,
                "docstatus": 1,
                "from_date": ["<=", self.from_date],
            },
            fields=list(fields.values()),
            order_by="from_date desc",
            limit=1,
        )
        if not assignment:
            frappe.throw("No submitted Salary Structure Assignment found for this employee on the From Date.")

        salary = sum(flt(assignment[0].get(name)) for name in fields.values())
        if not salary:
            frappe.throw("Total salary is zero in the Salary Structure Assignment.")

        factor = 1 if self.pay_type == "Full Pay" else 0.5
        extra = frappe.get_doc({
            "doctype": "Additional Salary",
            "employee": self.employee,
            "company": self.company,
            "salary_component": "WFH Allowance",
            "amount": flt(salary / 30 * factor * self.noof_days, 2),
            "payroll_date": self.to_date,
            "overwrite_salary_structure_amount": 0,
            "ref_doctype": self.doctype,
            "ref_docname": self.name,
        })
        extra.insert()
        extra.submit()

    def on_cancel(self):
        for name in frappe.get_all("Additional Salary", filters={
            "ref_doctype": self.doctype,
            "ref_docname": self.name,
            "docstatus": 1,
        }, pluck="name"):
            frappe.get_doc("Additional Salary", name).cancel()