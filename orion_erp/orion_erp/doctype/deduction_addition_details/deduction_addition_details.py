# Copyright (c) 2026, osama.ahmed@deliverydevs.com and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document


class DeductionAdditiondetails(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		additional_salary: DF.Link | None
		amount: DF.Float
		fine_no: DF.Int
		fine_total: DF.Float
		installment: DF.Data | None
		parent: DF.Data
		parentfield: DF.Data
		parenttype: DF.Data
		payroll_date: DF.Date | None
		proof: DF.Attach | None
		reason: DF.Data | None
		salary_component: DF.Link | None
		status: DF.Data | None
	# end: auto-generated types
	pass
