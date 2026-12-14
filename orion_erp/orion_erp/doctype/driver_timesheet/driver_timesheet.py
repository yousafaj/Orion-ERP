


# import calendar
# import re
# from collections import defaultdict
# from io import BytesIO
# from urllib.parse import parse_qs, urlparse
# from frappe.utils import add_days, date_diff, escape_html, getdate
# import frappe
# from frappe.model.document import Document
# from frappe.utils import flt
# from openpyxl import load_workbook

# OT1_RATE = 5  # AED per normal day OT hour
# OT2_RATE = 10  # AED per off day / holiday hour
# MAX_DAILY_HOURS = 18  # one day's hours above this is a typing mistake
# MAX_SHOWN = 60  # most messages shown in one popup


# class DriverTimesheet(Document):
#     def validate(self):
#         self.check_duplicate()
#         if self.docstatus == 0:
#             self.load_excel()
#         if self.docstatus < 2:
#             self.validate_excel_data()
#         self.calculate_amounts()

#     def before_submit(self):
#         missing = [str(row.badge) for row in self.entries if not row.employee]
#         if missing:
#             frappe.throw("Add employees for badge: " + ", ".join(missing))


#     def on_submit(self):
#         currency = frappe.db.get_value("Company", self.company, "default_currency")
#         for row in self.entries:
#             for component, amount in (
#                 ("OT1 Normal Day", row.ot1_amount),
#                 ("OT2 Off Day", row.ot2_amount),
#             ):
#                 if flt(amount) <= 0:
#                     continue
#                 extra = frappe.get_doc({
#                     "doctype": "Additional Salary",
#                     "employee": row.employee,
#                     "company": self.company,
#                     "currency": currency,
#                     "salary_component": component,
#                     "amount": amount,
#                     "payroll_date": self.to_date,
#                     "overwrite_salary_structure_amount": 0,
#                     "ref_doctype": self.doctype,
#                     "ref_docname": self.name,
#                 })
#                 extra.insert()
#                 extra.submit()

#         # Runs once, after both loops
#         frappe.enqueue(
#             "orion_erp.orion_erp.doctype.driver_timesheet.driver_timesheet.create_attendance",
#             queue="long",
#             timeout=3600,
#             timesheet=self.name,
#             enqueue_after_commit=True,
#         )

#     def on_cancel(self):
#         names = frappe.get_all(
#             "Additional Salary",
#             filters={"ref_doctype": self.doctype, "ref_docname": self.name, "docstatus": 1},
#             pluck="name",
#         )
#         for name in names:
#             frappe.get_doc("Additional Salary", name).cancel()

#     def validate_excel_data(self):
#         """The Excel is typed by hand, so check it against HR data before anything is paid."""
#         if not self.excel_file or not self.entries:
#             return

#         errors, warnings = [], []
#         start, end = getdate(self.from_date), getdate(self.to_date)

#         if start > end:
#             frappe.throw("From Date cannot be after To Date")
#         if (start.year, start.month) != (end.year, end.month):
#             frappe.throw("From Date and To Date must be in the same month")

#         sheet_rows, title = read_sheet_rows(get_excel_source(self.excel_file))

#         # 1. the file must be for the month selected on this document
#         match = re.search(r"MONTH\s+OF\s+([A-Za-z]{3})[A-Za-z]*\W*(\d{2,4})", title or "", re.I)
#         if match:
#             month, year = match.group(1).upper(), int(match.group(2)) % 100
#             if month != start.strftime("%b").upper() or year != start.year % 100:
#                 errors.append(
#                     f"The Excel says <b>{escape_html(match.group(0))}</b> but this timesheet is for "
#                     f"<b>{start.strftime('%b %Y')}</b>. Wrong file?"
#                 )

#         # 2. row by row: values, hours per day, totals
#         by_badge = defaultdict(list)
#         for r in sheet_rows:
#             who = f"Excel row {r['row']} (badge {r['badge'] or '-'}, {escape_html(r['name'])})"

#             if not r["badge"]:
#                 if r["days"] or r["bad"]:
#                     errors.append(f"{who}: hours entered but the badge is empty")
#                 continue
#             by_badge[r["badge"]].append(r)

#             for day, value in r["bad"]:
#                 errors.append(f"{who}, day {day}: <b>{escape_html(str(value))}</b> is not a number")

#             for day, hours in sorted(r["days"].items()):
#                 try:
#                     date = start.replace(day=day)
#                 except ValueError:
#                     errors.append(f"{who}, day {day}: this day does not exist in {start.strftime('%B %Y')}")
#                     continue
#                 if not start <= date <= end:
#                     errors.append(f"{who}, day {day}: outside the period {self.from_date} to {self.to_date}")
#                 if hours < 0:
#                     errors.append(f"{who}, day {day}: negative hours ({hours:g})")
#                 elif hours > MAX_DAILY_HOURS:
#                     errors.append(
#                         f"{who}, day {day}: <b>{hours:g} hours</b> is more than the {MAX_DAILY_HOURS} hour daily maximum"
#                     )

#             written = r["totals"].get("TOTAL HOURS")
#             added = sum(h for h in r["days"].values())
#             if written is not None and abs(written - added) > 0.01:
#                 errors.append(
#                     f"{who}: TOTAL HOURS in the Excel is {written:g} but the days add up to {added:g}"
#                 )

#         # 3. the same badge twice (the system would silently add them together)
#         for badge, rows in by_badge.items():
#             if len(rows) > 1:
#                 errors.append(
#                     f"Badge {badge} appears in Excel rows {', '.join(str(x['row']) for x in rows)}"
#                 )

#         # 4. badge -> employee
#         employee_of, badge_of = {}, {}
#         for badge in by_badge:
#             found = frappe.get_all(
#                 "Employee",
#                 filters={"attendance_device_id": badge},
#                 fields=["name", "employee_name", "status", "company", "date_of_joining", "relieving_date"],
#             )
#             if len(found) > 1:
#                 errors.append(
#                     f"Badge {badge} belongs to more than one employee: {', '.join(f.name for f in found)}"
#                 )
#             if len(found) != 1:
#                 continue  # "no employee found" is already reported by calculate_amounts
#             emp = found[0]
#             if emp.name in badge_of:
#                 errors.append(
#                     f"Badges {badge_of[emp.name]} and {badge} are both employee {emp.name} ({emp.employee_name})"
#                 )
#             badge_of[emp.name] = badge
#             employee_of[badge] = emp

#             who = f"Badge {badge} - {emp.employee_name}"
#             if emp.status != "Active":
#                 errors.append(f"{who}: employee is {emp.status}")
#             if emp.company != self.company:
#                 errors.append(f"{who}: employee belongs to {emp.company}, not {self.company}")

#             for day, hours in by_badge[badge][0]["days"].items():
#                 if hours <= 0:
#                     continue
#                 try:
#                     date = start.replace(day=day)
#                 except ValueError:
#                     continue
#                 if emp.date_of_joining and date < getdate(emp.date_of_joining):
#                     errors.append(f"{who}, day {day}: hours before the joining date {emp.date_of_joining}")
#                 if emp.relieving_date and date > getdate(emp.relieving_date):
#                     errors.append(f"{who}, day {day}: hours after the relieving date {emp.relieving_date}")

#         employees = list(badge_of)
#         if employees:
#             self.check_leave_and_attendance(by_badge, employee_of, employees, start, end, errors, warnings)
#             self.check_other_timesheets(employees, badge_of, start, end, errors)

#         # 5. our OT calculation against the OT written in the Excel
#         for entry in self.entries:
#             rows = by_badge.get(str(entry.badge))
#             if not rows or not rows[0]["totals"]:
#                 continue
#             for field, key in (("ot1_hours", "OT1"), ("ot2_hours", "OT2")):
#                 written = sum(r["totals"].get(key) or 0 for r in rows)
#                 if key in rows[0]["totals"] and abs(flt(entry.get(field)) - written) > 0.01:
#                     warnings.append(
#                         f"Badge {entry.badge}: {key} calculated here is {flt(entry.get(field)):g} "
#                         f"but the Excel shows {written:g}. Check the coloured off days and the daily hours."
#                     )

#         show_validation_result(errors, warnings)

#     def check_leave_and_attendance(self, by_badge, employee_of, employees, start, end, errors, warnings):
#         leaves = frappe.get_all(
#             "Leave Application",
#             filters={
#                 "employee": ["in", employees],
#                 "docstatus": ["<", 2],
#                 "status": ["in", ["Approved", "Open"]],
#                 "from_date": ["<=", end],
#                 "to_date": [">=", start],
#             },
#             fields=["name", "employee", "from_date", "to_date", "half_day", "half_day_date",
#                     "status", "docstatus", "leave_type"],
#         )
#         leave_on = defaultdict(list)  # (employee, date) -> leaves
#         for lv in leaves:
#             for i in range(date_diff(min(getdate(lv.to_date), end), max(getdate(lv.from_date), start)) + 1):
#                 leave_on[(lv.employee, add_days(max(getdate(lv.from_date), start), i))].append(lv)

#         attendance_on = {}
#         for a in frappe.get_all(
#             "Attendance",
#             filters={"employee": ["in", employees], "docstatus": 1,
#                      "attendance_date": ["between", [start, end]]},
#             fields=["employee", "attendance_date", "status", "leave_type"],
#         ):
#             attendance_on[(a.employee, getdate(a.attendance_date))] = a

#         for badge, rows in by_badge.items():
#             emp = employee_of.get(badge)
#             if not emp:
#                 continue
#             who = f"Badge {badge} - {emp.employee_name}"
#             for day, hours in sorted(rows[0]["days"].items()):
#                 if hours <= 0:
#                     continue
#                 try:
#                     date = start.replace(day=day)
#                 except ValueError:
#                     continue

#                 for lv in leave_on.get((emp.name, date), []):
#                     half = lv.half_day and lv.half_day_date and getdate(lv.half_day_date) == date
#                     if lv.status == "Approved" and lv.docstatus == 1:
#                         msg = (f"{who}, day {day}: {hours:g} hours entered but the employee is on "
#                                f"{'half day ' if half else ''}leave ({lv.leave_type}, {lv.name})")
#                         (warnings if half else errors).append(msg)
#                     else:
#                         warnings.append(
#                             f"{who}, day {day}: hours entered and a leave application {lv.name} is still pending"
#                         )

#                 att = attendance_on.get((emp.name, date))
#                 if att and att.status == "On Leave":
#                     errors.append(f"{who}, day {day}: hours entered but Attendance is marked On Leave")
#                 elif att and att.status == "Absent":
#                     errors.append(f"{who}, day {day}: hours entered but Attendance is marked Absent")
#                 elif att and att.status == "Half Day":
#                     warnings.append(f"{who}, day {day}: Attendance is Half Day but {hours:g} hours entered")

#     def check_other_timesheets(self, employees, badge_of, start, end, errors):
#         rows = frappe.db.sql(
#             """
#             select d.employee, p.name, p.site
#             from `tabDriver Timesheet Detail` d
#             join `tabDriver Timesheet` p on p.name = d.parent
#             where p.docstatus = 1 and p.name != %s
#               and p.from_date <= %s and p.to_date >= %s
#               and d.employee in %s
#             """,
#             (self.name or "", end, start, tuple(employees)),
#             as_dict=True,
#         )
#         for r in rows:
#             errors.append(
#                 f"Badge {badge_of.get(r.employee)} ({r.employee}) is already in submitted timesheet "
#                 f"{r.name} (site {r.site}) for an overlapping period"
#             )

#     def check_duplicate(self):
#         other = frappe.db.exists("Driver Timesheet", {
#             "company": self.company,
#             "site": self.site,
#             "from_date": self.from_date,
#             "to_date": self.to_date,
#             "docstatus": 1,
#             "name": ["!=", self.name],
#         })
#         if other:
#             frappe.throw(f"This site and period is already submitted in {other}")

#     def load_excel(self):
#         if not self.excel_file:
#             frappe.throw("Attach the client's Excel file")
#         if not self.excel_file.lower().endswith(".xlsx"):
#             frappe.throw("Only .xlsx files are supported")
#         if flt(self.daily_hours) <= 0:
#             frappe.throw("Enter the site's daily hours")

#         result, skipped = read_timesheet(get_excel_source(self.excel_file), flt(self.daily_hours))
#         if not result:
#             frappe.throw("No drivers with a badge number were found in the Excel file")

#         self.set("entries", [])
#         for badge, (ot1, ot2) in result.items():
#             self.append("entries", {"badge": badge, "ot1_hours": ot1, "ot2_hours": ot2})

#         if skipped:
#             rows = ", ".join(str(r) for r in skipped)
#             frappe.msgprint(f"Excel rows with OT but no badge (not added): {rows}")

#     # def calculate_amounts(self):
#     #     missing = []
#     #     for row in self.entries:
#     #         row.employee = frappe.db.get_value(
#     #             "Employee", {"attendance_device_id": row.badge}, "name"
#     #         )
#     #         if not row.employee:
#     #             missing.append(str(row.badge))

#     #         row.ot1_amount = flt(row.ot1_hours) * OT1_RATE
#     #         row.ot2_amount = flt(row.ot2_hours) * OT2_RATE

#     #     if missing and self.docstatus == 0:
#     #         frappe.msgprint("No employee found for badge: " + ", ".join(missing))


#     def calculate_amounts(self):
#         missing = []
#         grand_total = 0

#         for row in self.entries:
#             row.employee = frappe.db.get_value(
#                 "Employee", {"attendance_device_id": row.badge}, "name"
#             )
#             if not row.employee:
#                 missing.append(str(row.badge))

#             row.ot1_amount = flt(flt(row.ot1_hours) * OT1_RATE, 2)
#             row.ot2_amount = flt(flt(row.ot2_hours) * OT2_RATE, 2)
#             row.total_ot_amount = flt(row.ot1_amount + row.ot2_amount, 2)
#             grand_total += row.total_ot_amount

#         self.total_ot_amount = flt(grand_total, 2)

#         if missing and self.docstatus == 0:
#             frappe.msgprint("No employee found for badge: " + ", ".join(missing))


# def show_validation_result(errors, warnings):
#     def as_list(items):
#         shown = items[:MAX_SHOWN]
#         if len(items) > MAX_SHOWN:
#             shown.append(f"... and {len(items) - MAX_SHOWN} more")
#         return shown

#     if errors:
#         lines = as_list(errors)
#         if warnings:
#             lines += ["<i>Warnings:</i>"] + as_list(warnings)
#         frappe.throw(lines, title=f"{len(errors)} problem(s) in the timesheet", as_list=True)
#     if warnings:
#         frappe.msgprint(as_list(warnings), title="Please check", indicator="orange", as_list=True)


# def read_sheet_rows(source):
#     """Every data row exactly as typed: {row, badge, name, days{day: hours}, bad[(day, value)], totals{}}."""
#     sheet = load_workbook(source, data_only=True).worksheets[0]
#     title = " ".join(
#         str(c.value) for row in sheet.iter_rows(min_row=1, max_row=5) for c in row
#         if isinstance(c.value, str)
#     )
#     header_row, badge_col, name_col, day_cols, total_cols = None, None, None, {}, {}

#     for row in sheet.iter_rows():
#         titles = [str(c.value or "").strip().upper() for c in row]
#         if "BADGE" in titles:
#             header_row = row[0].row
#             for cell, t in zip(row, titles):
#                 if t == "BADGE":
#                     badge_col = cell.column
#                 elif t == "NAME":
#                     name_col = cell.column
#                 elif t.isdigit() and 1 <= int(t) <= 31:
#                     day_cols[int(t)] = cell.column
#                 elif t in ("TOTAL HOURS", "NWH", "OT1", "OT2"):
#                     total_cols[t] = cell.column
#             break

#     if not header_row or not day_cols:
#         frappe.throw("Header row with BADGE and day numbers was not found")

#     rows = []
#     for r in range(header_row + 1, sheet.max_row + 1):
#         days, bad = {}, []
#         for day, col in day_cols.items():
#             value = sheet.cell(r, col).value
#             if value is None or (isinstance(value, str) and not value.strip()):
#                 continue
#             try:
#                 if isinstance(value, bool):
#                     raise ValueError
#                 days[day] = float(value)
#             except (TypeError, ValueError):
#                 bad.append((day, value))

#         badge = sheet.cell(r, badge_col).value
#         if badge in (None, ""):
#             badge = ""
#         else:
#             badge = str(int(badge)) if isinstance(badge, float) else str(badge).strip()

#         totals = {}
#         for key, col in total_cols.items():
#             v = sheet.cell(r, col).value
#             if isinstance(v, (int, float)) and not isinstance(v, bool):
#                 totals[key] = float(v)

#         if not badge and not days and not bad:
#             continue
#         name = sheet.cell(r, name_col).value if name_col else ""
#         rows.append({"row": r, "badge": badge, "name": str(name or ""), "days": days, "bad": bad, "totals": totals})

#     return rows, title


# def get_excel_source(file_url):
#     """Return a local path, or the file's bytes when it is stored in S3."""
#     file = frappe.get_doc("File", {"file_url": file_url})
#     file.check_permission("read")

#     if file_url.startswith(("/files/", "/private/files/")):
#         return file.get_full_path()

#     from frappe_s3_attachment.controller import S3Operations

#     key = parse_qs(urlparse(file_url).query).get("key", [file.content_hash])[0]
#     s3 = S3Operations()
#     response = s3.S3_CLIENT.get_object(Bucket=s3.BUCKET, Key=key)
#     return BytesIO(response["Body"].read())


# def to_number(value):
#     try:
#         return float(value)
#     except (TypeError, ValueError):
#         return 0.0


# def is_off_day(cell):
#     """A coloured (not white) day cell is an off day or holiday."""
#     if cell.fill.fill_type != "solid":
#         return False
#     color = cell.fill.fgColor
#     if color.type == "rgb":
#         return color.rgb not in ("FFFFFFFF", "00FFFFFF")
#     if color.type == "theme":
#         return not (color.theme == 0 and not color.tint)
#     return color.indexed not in (1, 9, 64)


# def read_timesheet(path, daily_hours):
#     """Return ({badge: [ot1, ot2]}, skipped_row_numbers)."""
#     sheet = load_workbook(path, data_only=True).worksheets[0]
#     header_row, badge_col, day_cols = None, None, []

#     for row in sheet.iter_rows():
#         titles = [str(c.value or "").strip().upper() for c in row]
#         if "BADGE" in titles:
#             header_row = row[0].row
#             for cell, title in zip(row, titles):
#                 if title == "BADGE":
#                     badge_col = cell.column
#                 elif title.isdigit() and 1 <= int(title) <= 31:
#                     day_cols.append(cell.column)
#             break

#     if not header_row or not day_cols:
#         frappe.throw("Header row with BADGE and day numbers was not found")

#     result, skipped = {}, []
#     for r in range(header_row + 1, sheet.max_row + 1):
#         normal = off = normal_days = 0
#         for c in day_cols:
#             cell = sheet.cell(r, c)
#             hours = to_number(cell.value)
#             if is_off_day(cell):
#                 off += hours
#             elif hours > 0:
#                 normal += hours
#                 normal_days += 1

#         if not normal and not off:
#             continue

#         ot1 = max(normal - normal_days * daily_hours, 0)
#         badge = sheet.cell(r, badge_col).value
#         if badge in (None, ""):
#             if ot1 or off:
#                 skipped.append(r)
#             continue

#         badge = str(int(badge)) if isinstance(badge, float) else str(badge).strip()
#         totals = result.setdefault(badge, [0, 0])
#         totals[0] += ot1
#         totals[1] += off

#     return result, skipped



# def read_daily_hours(source):
#     """Return {badge: {day: hours}} for every day with hours above zero."""
#     sheet = load_workbook(source, data_only=True).worksheets[0]
#     badge_col, header_row, day_cols = None, None, {}

#     for row in sheet.iter_rows():
#         titles = [str(c.value or "").strip().upper() for c in row]
#         if "BADGE" in titles:
#             header_row = row[0].row
#             for cell, title in zip(row, titles):
#                 if title == "BADGE":
#                     badge_col = cell.column
#                 elif title.isdigit() and 1 <= int(title) <= 31:
#                     day_cols[int(title)] = cell.column
#             break

#     if not header_row or not day_cols:
#         frappe.throw("Header row with BADGE and day numbers was not found")

#     result = {}
#     for r in range(header_row + 1, sheet.max_row + 1):
#         badge = sheet.cell(r, badge_col).value
#         if badge in (None, ""):
#             continue
#         badge = str(int(badge)) if isinstance(badge, float) else str(badge).strip()
#         days = result.setdefault(badge, {})
#         for day, col in day_cols.items():
#             hours = to_number(sheet.cell(r, col).value)
#             if hours > 0:
#                 days[day] = days.get(day, 0) + hours
#     return result


# def create_attendance(timesheet):
#     doc = frappe.get_doc("Driver Timesheet", timesheet)
#     if doc.docstatus != 1:
#         return

#     data = read_daily_hours(get_excel_source(doc.excel_file))
#     start, end = getdate(doc.from_date), getdate(doc.to_date)
#     errors = []

#     for row in doc.entries:
#         for day, hours in data.get(row.badge, {}).items():
#             try:
#                 date = start.replace(day=day)
#                 if not start <= date <= end:
#                     continue
#                 if frappe.db.exists("Attendance", {
#                     "employee": row.employee,
#                     "attendance_date": date,
#                     "docstatus": ["<", 2],
#                 }):
#                     continue

#                 frappe.db.savepoint("attendance")
#                 attendance = frappe.get_doc({
#                     "doctype": "Attendance",
#                     "employee": row.employee,
#                     "company": doc.company,
#                     "attendance_date": date,
#                     "status": "Present",
#                     "working_hours": hours,
#                 })
#                 attendance.insert()
#                 attendance.submit()
#             except ValueError:
#                 continue  # day does not exist in this month
#             except Exception as e:
#                 frappe.db.rollback(save_point="attendance")
#                 errors.append(f"Badge {row.badge}, day {day}: {e}")

#     if errors:
#         frappe.log_error(title=f"Attendance errors {timesheet}", message="\n".join(errors))




import calendar
import re
from collections import defaultdict
from io import BytesIO
from urllib.parse import parse_qs, urlparse
from frappe.utils import add_days, date_diff, escape_html, getdate
import frappe
from frappe.model.document import Document
from frappe.utils import flt
from openpyxl import load_workbook

OT1_RATE = 5  # AED per normal day OT hour
OT2_RATE = 10  # AED per off day / holiday hour
MAX_DAILY_HOURS = 18  # one day's hours above this is a typing mistake
ABSENT_MARK = "AB"  # in the Excel: absent / leave
MAX_SHOWN = 60  # most messages shown in one popup


class DriverTimesheet(Document):
    def validate(self):
        self.check_duplicate()
        if self.docstatus == 0:
            self.load_excel()
        if self.docstatus < 2:
            self.validate_excel_data()
        self.calculate_amounts()

    def before_submit(self):
        missing = [str(row.badge) for row in self.entries if not row.employee]
        if missing:
            frappe.throw("Add employees for badge: " + ", ".join(missing))


    def on_submit(self):
        currency = frappe.db.get_value("Company", self.company, "default_currency")
        for row in self.entries:
            for component, amount in (
                ("OT1 Normal Day", row.ot1_amount),
                ("OT2 Off Day", row.ot2_amount),
            ):
                if flt(amount) <= 0:
                    continue
                extra = frappe.get_doc({
                    "doctype": "Additional Salary",
                    "employee": row.employee,
                    "company": self.company,
                    "currency": currency,
                    "salary_component": component,
                    "amount": amount,
                    "payroll_date": self.to_date,
                    "overwrite_salary_structure_amount": 0,
                    "ref_doctype": self.doctype,
                    "ref_docname": self.name,
                })
                extra.insert()
                extra.submit()

        # Runs once, after both loops
        frappe.enqueue(
            "orion_erp.orion_erp.doctype.driver_timesheet.driver_timesheet.create_attendance",
            queue="long",
            timeout=3600,
            timesheet=self.name,
            enqueue_after_commit=True,
        )

    def on_cancel(self):
        names = frappe.get_all(
            "Additional Salary",
            filters={"ref_doctype": self.doctype, "ref_docname": self.name, "docstatus": 1},
            pluck="name",
        )
        for name in names:
            frappe.get_doc("Additional Salary", name).cancel()

    def validate_excel_data(self):
        """The Excel is typed by hand, so check it against HR data before anything is paid."""
        if not self.excel_file or not self.entries:
            return

        errors, warnings = [], []
        start, end = getdate(self.from_date), getdate(self.to_date)

        if start > end:
            frappe.throw("From Date cannot be after To Date")
        if (start.year, start.month) != (end.year, end.month):
            frappe.throw("From Date and To Date must be in the same month")

        sheet_rows, title = read_sheet_rows(get_excel_source(self.excel_file))

        # 1. the file must be for the month selected on this document
        match = re.search(r"MONTH\s+OF\s+([A-Za-z]{3})[A-Za-z]*\W*(\d{2,4})", title or "", re.I)
        if match:
            month, year = match.group(1).upper(), int(match.group(2)) % 100
            if month != start.strftime("%b").upper() or year != start.year % 100:
                errors.append(
                    f"The Excel says <b>{escape_html(match.group(0))}</b> but this timesheet is for "
                    f"<b>{start.strftime('%b %Y')}</b>. Wrong file?"
                )

        # 2. row by row: values, hours per day, totals
        by_badge = defaultdict(list)
        for r in sheet_rows:
            who = f"Excel row {r['row']} (badge {r['badge'] or '-'}, {escape_html(r['name'])})"

            if not r["badge"]:
                if r["days"] or r["bad"]:
                    errors.append(f"{who}: hours entered but the badge is empty")
                continue
            by_badge[r["badge"]].append(r)

            for day, value in r["bad"]:
                errors.append(f"{who}, day {day}: <b>{escape_html(str(value))}</b> is not valid (use hours, 0 for present, or Ab)")

            for day, hours in sorted(r["days"].items()):
                try:
                    date = start.replace(day=day)
                except ValueError:
                    errors.append(f"{who}, day {day}: this day does not exist in {start.strftime('%B %Y')}")
                    continue
                if not start <= date <= end:
                    errors.append(f"{who}, day {day}: outside the period {self.from_date} to {self.to_date}")
                if hours < 0:
                    errors.append(f"{who}, day {day}: negative hours ({hours:g})")
                elif hours > MAX_DAILY_HOURS:
                    errors.append(
                        f"{who}, day {day}: <b>{hours:g} hours</b> is more than the {MAX_DAILY_HOURS} hour daily maximum"
                    )

            written = r["totals"].get("TOTAL HOURS")
            added = sum(h for h in r["days"].values())
            if written is not None and abs(written - added) > 0.01:
                errors.append(
                    f"{who}: TOTAL HOURS in the Excel is {written:g} but the days add up to {added:g}"
                )

        # 3. the same badge twice (the system would silently add them together)
        for badge, rows in by_badge.items():
            if len(rows) > 1:
                errors.append(
                    f"Badge {badge} appears in Excel rows {', '.join(str(x['row']) for x in rows)}"
                )

        # 4. badge -> employee
        employee_of, badge_of = {}, {}
        for badge in by_badge:
            found = frappe.get_all(
                "Employee",
                filters={"attendance_device_id": badge},
                fields=["name", "employee_name", "status", "company", "date_of_joining", "relieving_date"],
            )
            if len(found) > 1:
                errors.append(
                    f"Badge {badge} belongs to more than one employee: {', '.join(f.name for f in found)}"
                )
            if not found:
                errors.append(
                    f"Excel row {by_badge[badge][0]['row']}: badge <b>{badge}</b> "
                    f"({escape_html(by_badge[badge][0]['name'])}) has no employee in the system. "
                    f"Set this number as the Attendance Device ID on the Employee, then save again."
                )
            if len(found) != 1:
                continue
            emp = found[0]
            if emp.name in badge_of:
                errors.append(
                    f"Badges {badge_of[emp.name]} and {badge} are both employee {emp.name} ({emp.employee_name})"
                )
            badge_of[emp.name] = badge
            employee_of[badge] = emp

            who = f"Badge {badge} - {emp.employee_name}"
            if emp.status != "Active":
                errors.append(f"{who}: employee is {emp.status}")
            if emp.company != self.company:
                errors.append(f"{who}: employee belongs to {emp.company}, not {self.company}")

            first = by_badge[badge][0]
            for day, hours in first["days"].items():  # 0 means present, so it counts too
                try:
                    date = start.replace(day=day)
                except ValueError:
                    continue
                if emp.date_of_joining and date < getdate(emp.date_of_joining):
                    errors.append(f"{who}, day {day}: hours before the joining date {emp.date_of_joining}")
                if emp.relieving_date and date > getdate(emp.relieving_date):
                    errors.append(f"{who}, day {day}: hours after the relieving date {emp.relieving_date}")

            # every working day should be hours, 0 or Ab; an empty cell is usually a missed entry
            filled = set(first["days"]) | first["absent"]
            blanks = []
            for day in range(start.day, end.day + 1):
                if day in filled:
                    continue
                date = start.replace(day=day)
                if emp.date_of_joining and date < getdate(emp.date_of_joining):
                    continue
                if emp.relieving_date and date > getdate(emp.relieving_date):
                    continue
                blanks.append(str(day))
            if blanks:
                warnings.append(f"{who}: nothing entered (not hours, 0 or Ab) on day(s) {', '.join(blanks)}")

        employees = list(badge_of)
        if employees:
            self.check_leave_and_attendance(by_badge, employee_of, employees, start, end, errors, warnings)
            self.check_other_timesheets(employees, badge_of, start, end, errors)

        # 5. our OT calculation against the OT written in the Excel
        for entry in self.entries:
            rows = by_badge.get(str(entry.badge))
            if not rows or not rows[0]["totals"]:
                continue
            for field, key in (("ot1_hours", "OT1"), ("ot2_hours", "OT2")):
                written = sum(r["totals"].get(key) or 0 for r in rows)
                if key in rows[0]["totals"] and abs(flt(entry.get(field)) - written) > 0.01:
                    warnings.append(
                        f"Badge {entry.badge}: {key} calculated here is {flt(entry.get(field)):g} "
                        f"but the Excel shows {written:g}. Check the coloured off days and the daily hours."
                    )

        show_validation_result(errors, warnings)

    def check_leave_and_attendance(self, by_badge, employee_of, employees, start, end, errors, warnings):
        leaves = frappe.get_all(
            "Leave Application",
            filters={
                "employee": ["in", employees],
                "docstatus": ["<", 2],
                "status": ["in", ["Approved", "Open"]],
                "from_date": ["<=", end],
                "to_date": [">=", start],
            },
            fields=["name", "employee", "from_date", "to_date", "half_day", "half_day_date",
                    "status", "docstatus", "leave_type"],
        )
        leave_on = defaultdict(list)  # (employee, date) -> leaves
        for lv in leaves:
            for i in range(date_diff(min(getdate(lv.to_date), end), max(getdate(lv.from_date), start)) + 1):
                leave_on[(lv.employee, add_days(max(getdate(lv.from_date), start), i))].append(lv)

        attendance_on = {}
        for a in frappe.get_all(
            "Attendance",
            filters={"employee": ["in", employees], "docstatus": 1,
                     "attendance_date": ["between", [start, end]]},
            fields=["employee", "attendance_date", "status", "leave_type"],
        ):
            attendance_on[(a.employee, getdate(a.attendance_date))] = a

        for badge, rows in by_badge.items():
            emp = employee_of.get(badge)
            if not emp:
                continue
            who = f"Badge {badge} - {emp.employee_name}"
            for day in sorted(rows[0]["absent"]):
                try:
                    date = start.replace(day=day)
                except ValueError:
                    continue
                att = attendance_on.get((emp.name, date))
                if att and att.status == "Present":
                    warnings.append(f"{who}, day {day}: marked Ab in the Excel but Attendance shows Present")

            for day, hours in sorted(rows[0]["days"].items()):  # 0 = present, so it is checked too
                try:
                    date = start.replace(day=day)
                except ValueError:
                    continue
                entered = f"{hours:g} hours entered" if hours > 0 else "marked present (0)"

                for lv in leave_on.get((emp.name, date), []):
                    half = lv.half_day and lv.half_day_date and getdate(lv.half_day_date) == date
                    if lv.status == "Approved" and lv.docstatus == 1:
                        msg = (f"{who}, day {day}: {entered} but the employee is on "
                               f"{'half day ' if half else ''}leave ({lv.leave_type}, {lv.name})")
                        (warnings if half else errors).append(msg)
                    else:
                        warnings.append(
                            f"{who}, day {day}: {entered} and a leave application {lv.name} is still pending"
                        )

                att = attendance_on.get((emp.name, date))
                if att and att.status == "On Leave":
                    errors.append(f"{who}, day {day}: {entered} but Attendance is marked On Leave")
                elif att and att.status == "Absent":
                    errors.append(f"{who}, day {day}: {entered} but Attendance is marked Absent")
                elif att and att.status == "Half Day":
                    warnings.append(f"{who}, day {day}: Attendance is Half Day but {entered}")

    def check_other_timesheets(self, employees, badge_of, start, end, errors):
        rows = frappe.db.sql(
            """
            select d.employee, p.name, p.site
            from `tabDriver Timesheet Detail` d
            join `tabDriver Timesheet` p on p.name = d.parent
            where p.docstatus = 1 and p.name != %s
              and p.from_date <= %s and p.to_date >= %s
              and d.employee in %s
            """,
            (self.name or "", end, start, tuple(employees)),
            as_dict=True,
        )
        for r in rows:
            errors.append(
                f"Badge {badge_of.get(r.employee)} ({r.employee}) is already in submitted timesheet "
                f"{r.name} (site {r.site}) for an overlapping period"
            )

    def check_duplicate(self):
        other = frappe.db.exists("Driver Timesheet", {
            "company": self.company,
            "site": self.site,
            "from_date": self.from_date,
            "to_date": self.to_date,
            "docstatus": 1,
            "name": ["!=", self.name],
        })
        if other:
            frappe.throw(f"This site and period is already submitted in {other}")

    def load_excel(self):
        if not self.excel_file:
            frappe.throw("Attach the client's Excel file")
        if not self.excel_file.lower().endswith(".xlsx"):
            frappe.throw("Only .xlsx files are supported")
        if flt(self.daily_hours) <= 0:
            frappe.throw("Enter the site's daily hours")

        result, skipped = read_timesheet(get_excel_source(self.excel_file), flt(self.daily_hours))
        if not result:
            frappe.throw("No drivers with a badge number were found in the Excel file")

        self.set("entries", [])
        for badge, (ot1, ot2) in result.items():
            self.append("entries", {"badge": badge, "ot1_hours": ot1, "ot2_hours": ot2})

        if skipped:
            rows = ", ".join(str(r) for r in skipped)
            frappe.msgprint(f"Excel rows with OT but no badge (not added): {rows}")

    # def calculate_amounts(self):
    #     missing = []
    #     for row in self.entries:
    #         row.employee = frappe.db.get_value(
    #             "Employee", {"attendance_device_id": row.badge}, "name"
    #         )
    #         if not row.employee:
    #             missing.append(str(row.badge))

    #         row.ot1_amount = flt(row.ot1_hours) * OT1_RATE
    #         row.ot2_amount = flt(row.ot2_hours) * OT2_RATE

    #     if missing and self.docstatus == 0:
    #         frappe.msgprint("No employee found for badge: " + ", ".join(missing))


    def calculate_amounts(self):
        missing = []
        grand_total = 0

        for row in self.entries:
            row.employee = frappe.db.get_value(
                "Employee", {"attendance_device_id": row.badge}, "name"
            )
            if not row.employee:
                missing.append(str(row.badge))

            row.ot1_amount = flt(flt(row.ot1_hours) * OT1_RATE, 2)
            row.ot2_amount = flt(flt(row.ot2_hours) * OT2_RATE, 2)
            row.total_ot_amount = flt(row.ot1_amount + row.ot2_amount, 2)
            grand_total += row.total_ot_amount

        self.total_ot_amount = flt(grand_total, 2)

        if missing and self.docstatus == 0:
            frappe.msgprint("No employee found for badge: " + ", ".join(missing))


def show_validation_result(errors, warnings):
    def as_list(items):
        shown = items[:MAX_SHOWN]
        if len(items) > MAX_SHOWN:
            shown.append(f"... and {len(items) - MAX_SHOWN} more")
        return shown

    if errors:
        lines = as_list(errors)
        if warnings:
            lines += ["<i>Warnings:</i>"] + as_list(warnings)
        frappe.throw(lines, title=f"{len(errors)} problem(s) in the timesheet", as_list=True)
    if warnings:
        frappe.msgprint(as_list(warnings), title="Please check", indicator="orange", as_list=True)


def read_sheet_rows(source):
    """Every data row as typed: {row, badge, name, days{day: hours (0 = present, no OT)}, absent{days marked Ab}, bad[(day, value)], totals{}}."""
    sheet = load_workbook(source, data_only=True).worksheets[0]
    title = " ".join(
        str(c.value) for row in sheet.iter_rows(min_row=1, max_row=5) for c in row
        if isinstance(c.value, str)
    )
    header_row, badge_col, name_col, day_cols, total_cols = None, None, None, {}, {}

    for row in sheet.iter_rows():
        titles = [str(c.value or "").strip().upper() for c in row]
        if "BADGE" in titles:
            header_row = row[0].row
            for cell, t in zip(row, titles):
                if t == "BADGE":
                    badge_col = cell.column
                elif t == "NAME":
                    name_col = cell.column
                elif t.isdigit() and 1 <= int(t) <= 31:
                    day_cols[int(t)] = cell.column
                elif t in ("TOTAL HOURS", "NWH", "OT1", "OT2"):
                    total_cols[t] = cell.column
            break

    if not header_row or not day_cols:
        frappe.throw("Header row with BADGE and day numbers was not found")

    rows = []
    for r in range(header_row + 1, sheet.max_row + 1):
        days, absent, bad = {}, set(), []
        for day, col in day_cols.items():
            value = sheet.cell(r, col).value
            if value is None or (isinstance(value, str) and not value.strip()):
                continue
            if isinstance(value, str) and value.strip().upper() == ABSENT_MARK:
                absent.add(day)  # absent / leave: nothing to pay or check here
                continue
            try:
                if isinstance(value, bool):
                    raise ValueError
                days[day] = float(value)
            except (TypeError, ValueError):
                bad.append((day, value))

        badge = sheet.cell(r, badge_col).value
        if badge in (None, ""):
            badge = ""
        else:
            badge = str(int(badge)) if isinstance(badge, float) else str(badge).strip()

        totals = {}
        for key, col in total_cols.items():
            v = sheet.cell(r, col).value
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                totals[key] = float(v)

        if not badge and not days and not bad and not absent:
            continue
        name = sheet.cell(r, name_col).value if name_col else ""
        rows.append({"row": r, "badge": badge, "name": str(name or ""), "days": days, "absent": absent, "bad": bad, "totals": totals})

    return rows, title


def get_excel_source(file_url):
    """Return a local path, or the file's bytes when it is stored in S3."""
    file = frappe.get_doc("File", {"file_url": file_url})
    file.check_permission("read")

    if file_url.startswith(("/files/", "/private/files/")):
        return file.get_full_path()

    from frappe_s3_attachment.controller import S3Operations

    key = parse_qs(urlparse(file_url).query).get("key", [file.content_hash])[0]
    s3 = S3Operations()
    response = s3.S3_CLIENT.get_object(Bucket=s3.BUCKET, Key=key)
    return BytesIO(response["Body"].read())


def to_number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def is_off_day(cell):
    """A coloured (not white) day cell is an off day or holiday."""
    if cell.fill.fill_type != "solid":
        return False
    color = cell.fill.fgColor
    if color.type == "rgb":
        return color.rgb not in ("FFFFFFFF", "00FFFFFF")
    if color.type == "theme":
        return not (color.theme == 0 and not color.tint)
    return color.indexed not in (1, 9, 64)


def read_timesheet(path, daily_hours):
    """Return ({badge: [ot1, ot2]}, skipped_row_numbers)."""
    sheet = load_workbook(path, data_only=True).worksheets[0]
    header_row, badge_col, day_cols = None, None, []

    for row in sheet.iter_rows():
        titles = [str(c.value or "").strip().upper() for c in row]
        if "BADGE" in titles:
            header_row = row[0].row
            for cell, title in zip(row, titles):
                if title == "BADGE":
                    badge_col = cell.column
                elif title.isdigit() and 1 <= int(title) <= 31:
                    day_cols.append(cell.column)
            break

    if not header_row or not day_cols:
        frappe.throw("Header row with BADGE and day numbers was not found")

    result, skipped = {}, []
    for r in range(header_row + 1, sheet.max_row + 1):
        normal = off = normal_days = 0
        for c in day_cols:
            cell = sheet.cell(r, c)
            hours = to_number(cell.value)
            if is_off_day(cell):
                off += hours
            elif hours > 0:
                normal += hours
                normal_days += 1

        if not normal and not off:
            continue

        ot1 = max(normal - normal_days * daily_hours, 0)
        badge = sheet.cell(r, badge_col).value
        if badge in (None, ""):
            if ot1 or off:
                skipped.append(r)
            continue

        badge = str(int(badge)) if isinstance(badge, float) else str(badge).strip()
        totals = result.setdefault(badge, [0, 0])
        totals[0] += ot1
        totals[1] += off

    return result, skipped



def read_daily_hours(source):
    """Return {badge: {day: hours}} for every day marked present (hours, or 0 for no OT). Ab and blanks are left out."""
    sheet = load_workbook(source, data_only=True).worksheets[0]
    badge_col, header_row, day_cols = None, None, {}

    for row in sheet.iter_rows():
        titles = [str(c.value or "").strip().upper() for c in row]
        if "BADGE" in titles:
            header_row = row[0].row
            for cell, title in zip(row, titles):
                if title == "BADGE":
                    badge_col = cell.column
                elif title.isdigit() and 1 <= int(title) <= 31:
                    day_cols[int(title)] = cell.column
            break

    if not header_row or not day_cols:
        frappe.throw("Header row with BADGE and day numbers was not found")

    result = {}
    for r in range(header_row + 1, sheet.max_row + 1):
        badge = sheet.cell(r, badge_col).value
        if badge in (None, ""):
            continue
        badge = str(int(badge)) if isinstance(badge, float) else str(badge).strip()
        days = result.setdefault(badge, {})
        for day, col in day_cols.items():
            value = sheet.cell(r, col).value
            if value is None or isinstance(value, bool):
                continue
            try:
                hours = float(value)  # "Ab", blanks and text are skipped
            except (TypeError, ValueError):
                continue
            if hours >= 0:
                days[day] = days.get(day, 0) + hours  # 0 = present with no OT
    return result


def create_attendance(timesheet):
    doc = frappe.get_doc("Driver Timesheet", timesheet)
    if doc.docstatus != 1:
        return

    data = read_daily_hours(get_excel_source(doc.excel_file))
    start, end = getdate(doc.from_date), getdate(doc.to_date)
    errors = []

    for badge, days in data.items():
        employee = frappe.db.get_value("Employee", {"attendance_device_id": badge}, "name")
        if not employee:
            continue
        for day, hours in days.items():
            try:
                date = start.replace(day=day)
                if not start <= date <= end:
                    continue
                if frappe.db.exists("Attendance", {
                    "employee": employee,
                    "attendance_date": date,
                    "docstatus": ["<", 2],
                }):
                    continue

                frappe.db.savepoint("attendance")
                attendance = frappe.get_doc({
                    "doctype": "Attendance",
                    "employee": employee,
                    "company": doc.company,
                    "attendance_date": date,
                    "status": "Present",
                    "working_hours": hours,
                })
                attendance.insert()
                attendance.submit()
            except ValueError:
                continue  # day does not exist in this month
            except Exception as e:
                frappe.db.rollback(save_point="attendance")
                errors.append(f"Badge {badge}, day {day}: {e}")

    if errors:
        frappe.log_error(title=f"Attendance errors {timesheet}", message="\n".join(errors))