# import datetime

# import frappe
# from erpnext.setup.doctype.employee.employee import is_holiday
# from frappe.model.document import Document
# from frappe.utils import flt, getdate
# from openpyxl import load_workbook

# from orion_erp.orion_erp.doctype.driver_timesheet.driver_timesheet import get_excel_source, is_off_day


# class PestControlTimesheet(Document):
#     def validate(self):
#         start, end = getdate(self.from_date), getdate(self.to_date)
#         sheet = load_workbook(get_excel_source(self.excel_file), data_only=True).worksheets[0]
#         date_cell = next((c for row in sheet.iter_rows() for c in row if str(c.value).strip() == "Date"), None)
#         if not date_cell:
#             frappe.throw("'Date' column not found in the Excel")

#         self.set("entries", [])
#         self.attendance_days = []

#         # one column per employee, on the right of the Date column
#         for col in range(date_cell.column + 1, sheet.max_column + 1):
#             heading = str(sheet.cell(date_cell.row, col).value or "").strip()
#             if not heading:
#                 continue
#             emp = get_employee(heading, self.company)
#             normal = holiday = 0

#             for r in range(date_cell.row + 1, sheet.max_row + 1):
#                 date = sheet.cell(r, date_cell.column).value
#                 if not isinstance(date, datetime.datetime) or not start <= date.date() <= end:
#                     continue
#                 cell = sheet.cell(r, col)
#                 if not isinstance(cell.value, (int, float)) or cell.value <= 0:
#                     continue  # blank, 0 or Ab

#                 if is_off_day(cell) or is_holiday(emp.name, date.date(), raise_exception=False):
#                     holiday += cell.value
#                 else:
#                     normal += max(cell.value - flt(self.daily_hours), 0)
#                 self.attendance_days.append((emp.name, date.date(), cell.value))

#             # basic / 30 days / daily hours x rate x OT hours
#             hourly = flt(emp.basic) / 30 / flt(self.daily_hours)
#             # self.append("entries", {
#             #     "employee": emp.name,
#             #     "employee_name": emp.employee_name,
#             #     "basic_salary": emp.basic,
#             #     "normal_ot_hours": normal,
#             #     "holiday_ot_hours": holiday,
#             #     "normal_ot_amount": flt(hourly * 1.25 * normal, 2),
#             #     "holiday_ot_amount": flt(hourly * 1.5 * holiday, 2),
#             # })

#             ot1_amount = flt(hourly * 1.25 * normal, 2)
#             ot2_amount = flt(hourly * 1.5 * holiday, 2)
#             self.append("entries", {
#                 "employee": emp.name,
#                 "ot1_hours": normal,
#                 "ot2_hours": holiday,
#                 "ot1_amount": ot1_amount,
#                 "ot2_amount": ot2_amount,
#                 "total_ot_amount": flt(ot1_amount + ot2_amount, 2),
#             })

#         if not self.attendance_days:
#             frappe.throw("No hours found between From Date and To Date")

#     def before_submit(self):
#         if frappe.db.exists("Pest Control Timesheet", {
#             "company": self.company, "docstatus": 1, "name": ["!=", self.name],
#             "from_date": ["<=", self.to_date], "to_date": [">=", self.from_date],
#         }):
#             frappe.throw("A timesheet is already submitted for these dates")

#     def on_submit(self):
#         for row in self.entries:
#             self.create_additional_salary(row.employee, "OT1 Normal Day", row.ot1_amount)
#             self.create_additional_salary(row.employee, "OT2 Off Day", row.ot2_amount)
#         # for row in self.entries:
#         #     self.create_additional_salary(row.employee, "OT1 Normal Day", row.normal_ot_amount)
#         #     self.create_additional_salary(row.employee, "OT2 Off Day", row.holiday_ot_amount)

#         for employee, date, hours in self.attendance_days:
#             if frappe.db.exists("Attendance", {"employee": employee, "attendance_date": date, "docstatus": ["<", 2]}):
#                 continue
#             attendance = frappe.get_doc({
#                 "doctype": "Attendance",
#                 "employee": employee,
#                 "company": self.company,
#                 "attendance_date": date,
#                 "status": "Present",
#                 "working_hours": hours,
#             })
#             attendance.insert()
#             attendance.submit()

#     def create_additional_salary(self, employee, component, amount):
#         if flt(amount) <= 0:
#             return
#         doc = frappe.get_doc({
#             "doctype": "Additional Salary",
#             "employee": employee,
#             "company": self.company,
#             "currency": frappe.db.get_value("Company", self.company, "default_currency"),
#             "salary_component": component,
#             "amount": amount,
#             "payroll_date": self.to_date,
#             "overwrite_salary_structure_amount": 0,
#             "ref_doctype": self.doctype,
#             "ref_docname": self.name,
#         })
#         doc.insert()
#         doc.submit()

#     def on_cancel(self):
#         for name in frappe.get_all(
#             "Additional Salary",
#             filters={"ref_doctype": self.doctype, "ref_docname": self.name, "docstatus": 1},
#             pluck="name",
#         ):
#             frappe.get_doc("Additional Salary", name).cancel()


# def get_employee(heading, company):
#     """Excel heading must be the Employee ID."""
#     emp = frappe.get_doc("Employee", heading)
#     if emp.status != "Active":
#         frappe.throw(f"{heading} is not Active, the status is {emp.status}")

#     emp.basic = get_basic_salary(emp)
#     if not emp.basic:
#         frappe.throw(f"Basic Salary is missing in Job Offer Terms for {emp.employee_name}")
#     return emp


# def get_basic_salary(emp):
#     """Value of the 'Basic Salary' row in the employee's Job Offer Terms table."""
#     for table in emp.meta.get_table_fields():
#         if table.options != "Job Offer Term":
#             continue
#         for row in emp.get(table.fieldname):
#             if row.offer_term == "Basic Salary":
#                 return flt(row.value)
#     return 0


import datetime

import frappe
from erpnext.setup.doctype.employee.employee import is_holiday
from frappe.model.document import Document
from frappe.utils import flt, getdate
from openpyxl import load_workbook

from orion_erp.orion_erp.doctype.driver_timesheet.driver_timesheet import get_excel_source, is_off_day


class PestControlTimesheet(Document):
    def validate(self):
        start, end = getdate(self.from_date), getdate(self.to_date)
        sheet = load_workbook(get_excel_source(self.excel_file), data_only=True).worksheets[0]
        date_cell = next((c for row in sheet.iter_rows() for c in row if str(c.value).strip() == "Date"), None)
        if not date_cell:
            frappe.throw("'Date' column not found in the Excel")

        # remember the hours in the table before it is rebuilt
        typed = {row.employee: (flt(row.ot1_hours), flt(row.ot2_hours)) for row in self.entries}
        self.set("entries", [])
        self.attendance_days = []

        # one column per employee, on the right of the Date column
        for col in range(date_cell.column + 1, sheet.max_column + 1):
            heading = str(sheet.cell(date_cell.row, col).value or "").strip()
            if not heading:
                continue

            emp = get_employee(heading)
            if emp.name in [row.employee for row in self.entries]:
                frappe.throw(f"{emp.name} is in two columns of the Excel")

            normal = holiday = 0
            for r in range(date_cell.row + 1, sheet.max_row + 1):
                date = sheet.cell(r, date_cell.column).value
                if not isinstance(date, datetime.datetime) or not start <= date.date() <= end:
                    continue
                cell = sheet.cell(r, col)
                if not isinstance(cell.value, (int, float)) or cell.value <= 0:
                    continue  # blank, 0 or Ab

                if is_off_day(cell) or is_holiday(emp.name, date.date(), raise_exception=False):
                    holiday += cell.value
                else:
                    normal += max(cell.value - flt(self.daily_hours), 0)
                self.attendance_days.append((emp.name, date.date(), cell.value))

            if self.manual_ot_hours and emp.name in typed:
                normal, holiday = typed[emp.name]

            # basic / 30 days / daily hours x rate x OT hours
            hourly = flt(emp.basic) / 30 / flt(self.daily_hours)
            ot1_amount = flt(hourly * 1.25 * normal, 2)
            ot2_amount = flt(hourly * 1.5 * holiday, 2)
            self.append("entries", {
                "employee": emp.name,
                "ot1_hours": normal,
                "ot2_hours": holiday,
                "ot1_amount": ot1_amount,
                "ot2_amount": ot2_amount,
                "total_ot_amount": flt(ot1_amount + ot2_amount, 2),
            })

        if not self.attendance_days:
            frappe.throw("No hours found between From Date and To Date")

    def before_submit(self):
        if frappe.db.exists("Pest Control Timesheet", {
            "company": self.company, "docstatus": 1, "name": ["!=", self.name],
            "from_date": ["<=", self.to_date], "to_date": [">=", self.from_date],
        }):
            frappe.throw("A timesheet is already submitted for these dates")

    def on_submit(self):
        for row in self.entries:
            self.create_additional_salary(row.employee, "OT1 Normal Day", row.ot1_amount)
            self.create_additional_salary(row.employee, "OT2 Off Day", row.ot2_amount)

        for employee, date, hours in self.attendance_days:
            if frappe.db.exists("Attendance", {"employee": employee, "attendance_date": date, "docstatus": ["<", 2]}):
                continue
            attendance = frappe.get_doc({
                "doctype": "Attendance",
                "employee": employee,
                "company": frappe.db.get_value("Employee", employee, "company"),
                "attendance_date": date,
                "status": "Present",
                "working_hours": hours,
            })
            attendance.insert()
            attendance.submit()

    def create_additional_salary(self, employee, component, amount):
        if flt(amount) <= 0:
            return
        company = frappe.db.get_value("Employee", employee, "company")
        doc = frappe.get_doc({
            "doctype": "Additional Salary",
            "employee": employee,
            "company": company,
            "currency": frappe.db.get_value("Company", company, "default_currency"),
            "salary_component": component,
            "amount": amount,
            "payroll_date": self.to_date,
            "overwrite_salary_structure_amount": 0,
            "ref_doctype": self.doctype,
            "ref_docname": self.name,
        })
        doc.insert()
        doc.submit()

    def on_cancel(self):
        for name in frappe.get_all(
            "Additional Salary",
            filters={"ref_doctype": self.doctype, "ref_docname": self.name, "docstatus": 1},
            pluck="name",
        ):
            frappe.get_doc("Additional Salary", name).cancel()


def get_employee(heading):
    """Excel heading must be the Employee ID."""
    emp = frappe.get_doc("Employee", heading)
    if emp.status != "Active":
        frappe.throw(f"{heading} is not Active, the status is {emp.status}")

    emp.basic = get_basic_salary(emp)
    if not emp.basic:
        frappe.throw(f"Basic Salary is missing in Job Offer Terms for {emp.employee_name}")
    return emp


def get_basic_salary(emp):
    """Value of the 'Basic Salary' row in the employee's Job Offer Terms table."""
    for table in emp.meta.get_table_fields():
        if table.options != "Job Offer Term":
            continue
        for row in emp.get(table.fieldname):
            if row.offer_term == "Basic Salary":
                return flt(row.value)
    return 0