// frappe.ui.form.on("Pest Control Timesheet", {
// 	refresh(frm) {
// 		frm.set_df_property("entries", "cannot_add_rows", true);
// 	},
// 	from_date(frm) {
// 		if (frm.doc.from_date) {
// 			frm.set_value("to_date", moment(frm.doc.from_date).endOf("month").format("YYYY-MM-DD"));
// 		}
// 	},
// 	excel_file(frm) {
// 		frm.clear_table("entries");
// 		frm.refresh_field("entries");
// 	},
// });



frappe.ui.form.on("Pest Control Timesheet", {
	refresh(frm) {
		frm.set_df_property("entries", "cannot_add_rows", true);
		toggle_ot_hours(frm);
	},
	manual_ot_hours(frm) {
		toggle_ot_hours(frm);
	},
	from_date(frm) {
		if (frm.doc.from_date) {
			frm.set_value("to_date", moment(frm.doc.from_date).endOf("month").format("YYYY-MM-DD"));
		}
	},
	excel_file(frm) {
		frm.clear_table("entries");
		frm.refresh_field("entries");
	},
});

function toggle_ot_hours(frm) {
	const read_only = frm.doc.manual_ot_hours ? 0 : 1;
	["ot1_hours", "ot2_hours"].forEach((field) => {
		frm.fields_dict.entries.grid.update_docfield_property(field, "read_only", read_only);
	});
}