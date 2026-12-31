import frappe
from frappe.utils import add_days, date_diff, flt, getdate
from hrms.payroll.doctype.salary_slip.salary_slip import SalarySlip


class CustomSalarySlip(SalarySlip):
    def get_working_days_details(self, *args, **kwargs):
        super().get_working_days_details(*args, **kwargs)

        settled = self.get_settled_leave_days()
        if settled:
            self.payment_days = max(flt(self.payment_days) - settled, 0)

    def get_settled_leave_days(self):
        rows = frappe.db.sql("""
            select lp.`from` as from_date, lp.`to` as to_date
            from `tabLeave Pay` lp
            inner join `tabLeave Settlement` ls on ls.name = lp.parent
            where ls.docstatus = 1
                and ls.employee = %s
                and ls.type_of_settlement = 'Vacation Settlement'
                and lp.`from` <= %s
                and lp.`to` >= %s
        """, (self.employee, self.end_date, self.start_date), as_dict=True)

        days = set()
        for row in rows:
            start = max(getdate(row.from_date), getdate(self.start_date))
            end = min(getdate(row.to_date), getdate(self.end_date))
            for i in range(date_diff(end, start) + 1):
                days.add(add_days(start, i))

        return len(days)