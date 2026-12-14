# Copyright (c) 2026, osama.ahmed@deliverydevs.com and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document


class DriverTimesheetDetail(Document):
	# begin: auto-generated types
	# This code is auto-generated. Do not modify anything in this block.

	from typing import TYPE_CHECKING

	if TYPE_CHECKING:
		from frappe.types import DF

		badge: DF.Data | None
		employee: DF.Link | None
		ot1_amount: DF.Currency
		ot1_hours: DF.Float
		ot2_amount: DF.Currency
		ot2_hours: DF.Float
		parent: DF.Data
		parentfield: DF.Data
		parenttype: DF.Data
		total_ot_amount: DF.Float
	# end: auto-generated types
	pass
