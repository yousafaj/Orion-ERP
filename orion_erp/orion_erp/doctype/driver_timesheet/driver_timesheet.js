frappe.ui.form.on("Driver Timesheet", {
	refresh(frm) {
		// Rows come only from the Excel file
		frm.set_df_property("entries", "cannot_add_rows", true);
		frm.set_df_property("entries", "cannot_delete_rows", true);

		if (frm.doc.docstatus === 0) {
			frm.set_intro(__("Attach the client's Excel (.xlsx), then click Save."));
		}
	},

	from_date(frm) {
		if (frm.doc.from_date) {
			frm.set_value("to_date", moment(frm.doc.from_date).endOf("month").format("YYYY-MM-DD"));
		}
	},

	excel_file(frm) {
		// Old rows belong to the old file
		if (frm.doc.docstatus === 0) {
			frm.clear_table("entries");
			frm.refresh_field("entries");
		}
	},
});