// Copyright (c) 2026, osama.ahmed@deliverydevs.com and contributors
// For license information, please see license.txt

const MANDATORY_TRAININGS = [
	"Basic First Aid",
	"Basic Fire Fighting",
	"Fire Safety",
	"H2S Awareness and Escape Level II",
	"Onshore HSE Induction + ADNOC Life Saving Rules",
	"Defensive/Desert Driving (DDC)",
	"ADNOC Document For Safe Driving (ADSD)",
];

const TARGET_TABLE = "documents";

// Field on Pre-Employment Training that links to Employee (change if different)
const EMPLOYEE_FIELD = "employee_id";

// Adds any missing mandatory trainings, keeps rows that already exist
function ensure_mandatory_rows(frm) {
	// drop empty rows (no name)
	frm.doc[TARGET_TABLE] = (frm.doc[TARGET_TABLE] || []).filter((r) => r.name1);

	const existing = frm.doc[TARGET_TABLE].map((r) => (r.name1 || "").trim().toLowerCase());

	MANDATORY_TRAININGS.forEach((t) => {
		if (!existing.includes(t.toLowerCase())) {
			frm.add_child(TARGET_TABLE, { name1: t });
		}
	});

	// renumber rows
	frm.doc[TARGET_TABLE].forEach((r, i) => (r.idx = i + 1));
	frm.refresh_field(TARGET_TABLE);
}

// The Link field to Employee on this form (found automatically, so the field name doesn't matter)
function get_employee_field(frm) {
	if (frm.fields_dict[EMPLOYEE_FIELD]) return EMPLOYEE_FIELD;
	const f = Object.values(frm.fields_dict).find(
		(f) => f.df.fieldtype === "Link" && f.df.options === "Employee"
	);
	return f ? f.df.fieldname : EMPLOYEE_FIELD;
}

// Finds the Visa Processing record for this form
// async function find_visa_name(frm) {
// 	const VISA_DOCTYPE = "Visa Processing";
// 	const latest = (filters) => frappe.db.get_list(VISA_DOCTYPE, {
// 		filters, fields: ["name"], order_by: "modified desc", limit: 1,
// 	});

// 	// 1. Employee selected on this form -> Employee.custom_visa_processing
// 	const employee = frm.doc[get_employee_field(frm)];
// 	if (employee) {
// 		const r = await frappe.db.get_value("Employee", employee, "custom_visa_processing");
// 		if (r.message && r.message.custom_visa_processing) {
// 			return r.message.custom_visa_processing;
// 		}
// 	}

// 	if (frm.doc.job_applicant) {
// 		// 2. Employee created from this Job Applicant
// 		const emps = await frappe.db.get_list("Employee", {
// 			filters: { job_applicant: frm.doc.job_applicant, custom_visa_processing: ["!=", ""] },
// 			fields: ["custom_visa_processing"],
// 			order_by: "modified desc",
// 			limit: 1,
// 		});
// 		if (emps.length) return emps[0].custom_visa_processing;

// 		// 3. Fallback: Visa Processing under the applicant (or another record with the same email)
// 		let rows = await latest({ job_applicant: frm.doc.job_applicant });
// 		if (rows.length) return rows[0].name;

// 		const r = await frappe.db.get_value("Job Applicant", frm.doc.job_applicant, "email_id");
// 		const email = ((r.message && r.message.email_id) || "").trim();
// 		if (email) {
// 			const others = await frappe.db.get_list("Job Applicant", {
// 				filters: { email_id: email }, fields: ["name"], limit: 20,
// 			});
// 			const names = others.map((o) => o.name);
// 			if (names.length) {
// 				rows = await latest({ job_applicant: ["in", names] });
// 				if (rows.length) return rows[0].name;
// 			}
// 		}
// 	}
// 	return null;
// }

// Runs the fetch and shows any failure instead of failing silently
async function safe_load(frm) {
	try {
		await load_certificates_from_visa(frm);
	} catch (e) {
		console.error("Fetch from Visa Processing failed", e);
		ensure_mandatory_rows(frm);
		frappe.msgprint({
			title: __("Fetch from Visa Processing failed"),
			indicator: "red",
			message: (e && e.message) || String(e),
		});
	}
}

async function load_certificates_from_visa(frm) {
	const employee = frm.doc[get_employee_field(frm)];
	frm.clear_table(TARGET_TABLE);

	if (!employee) {
		ensure_mandatory_rows(frm);
		return;
	}

	const r = await frappe.call({
		method: "orion_erp.orion_erp.doctype.pre_employment_training.pre_employment_training.get_employee_details",
		args: { employee },
	});

	for (const [field, value] of Object.entries(r.message.fields)) {
		if (value) await frm.set_value(field, value);
	}
	r.message.certificates.forEach((row) => frm.add_child(TARGET_TABLE, row));
	ensure_mandatory_rows(frm);
}

// async function find_visa_name(frm, emp) {
// 	if (emp.custom_visa_processing) return emp.custom_visa_processing;

// 	const applicant = emp.job_applicant || frm.doc.job_applicant || emp.custom_source_of_the_hiring;
// 	if (!applicant) return null;

// 	const latest = (filters) => frappe.db.get_list("Visa Processing", {
// 		filters, fields: ["name"], order_by: "modified desc", limit: 1,
// 	});

// 	let rows = await latest({ job_applicant: applicant });
// 	if (rows.length) return rows[0].name;

// 	// another applicant record with the same email
// 	const r = await frappe.db.get_value("Job Applicant", applicant, "email_id");
// 	const email = ((r.message && r.message.email_id) || "").trim();
// 	if (!email) return null;

// 	const others = await frappe.db.get_list("Job Applicant", {
// 		filters: { email_id: email }, fields: ["name"], limit: 20,
// 	});
// 	if (!others.length) return null;

// 	rows = await latest({ job_applicant: ["in", others.map((o) => o.name)] });
// 	return rows.length ? rows[0].name : null;
// }

// async function load_certificates_from_visa(frm) {
// 	const employee = frm.doc[get_employee_field(frm)];
// 	frm.clear_table(TARGET_TABLE);

// 	if (!employee) {
// 		ensure_mandatory_rows(frm);
// 		return;
// 	}

// 	// const emp = await frappe.db.get_doc("Employee", employee);
// 	// const visa_name = await find_visa_name(frm, emp);
// 	const visa = visa_name ? await frappe.db.get_doc("Visa Processing", visa_name) : {};

// 	const from_visa = (visa.certificates || []).length > 0;
// 	const rows = (from_visa ? visa.certificates : emp.custom_certificates) || [];

// 	rows.forEach((src) => {
// 		frm.add_child(TARGET_TABLE, {
// 			name1: src.certification_name,
// 			issued_date: src.date_of_issue,
// 			expiry_date: src.date_of_expiry,
// 			attachment: src.attachment,
// 		});
// 	});
// 	ensure_mandatory_rows(frm);

// 	frappe.show_alert({
// 		message: rows.length
// 			? __("{0} certificate(s) fetched from {1}", [rows.length, from_visa ? visa_name : employee])
// 			: __("No certificates found on Visa Processing or Employee"),
// 		indicator: rows.length ? "green" : "orange",
// 	}, 7);
// }

// Fills the Documents table from the Visa Processing certificates
// async function load_certificates_from_visa(frm) {
// 	const emp_field = get_employee_field(frm);
// 	console.log("Fetch certificates: employee field =", emp_field,
// 		"| employee =", frm.doc[emp_field], "| applicant =", frm.doc.job_applicant);
// 	const VISA_CHILD_TABLE = "certificates";
// 	const MAP = {
// 		certification_name: "name1",
// 		date_of_issue: "issued_date",
// 		date_of_expiry: "expiry_date",
// 		attachment: "attachment",
// 	};

// 	frm.clear_table(TARGET_TABLE);

// 	if (!frm.doc[emp_field] && !frm.doc.job_applicant) {
// 		ensure_mandatory_rows(frm);
// 		return;
// 	}

// 	const visa_name = await find_visa_name(frm);
// 	console.log("Fetch certificates: Visa Processing found =", visa_name);
// 	if (!visa_name) {
// 		ensure_mandatory_rows(frm);
// 		frappe.show_alert({
// 			message: __("No Visa Processing record found for this employee or applicant"),
// 			indicator: "orange",
// 		}, 7);
// 		return;
// 	}

// 	const visa = await frappe.db.get_doc("Visa Processing", visa_name);
// 	const rows = visa[VISA_CHILD_TABLE] || [];
// 	rows.forEach((src) => {
// 		const row = frm.add_child(TARGET_TABLE);
// 		Object.keys(MAP).forEach((k) => {
// 			row[MAP[k]] = src[k];
// 		});
// 	});
// 	frm.refresh_field(TARGET_TABLE);

// 	// add whichever of the 7 trainings weren't in the visa certificates
// 	ensure_mandatory_rows(frm);
// 	frappe.show_alert({
// 		message: __("{0} certificate(s) fetched from {1}", [rows.length, visa_name]),
// 		indicator: "green",
// 	});
// }

frappe.ui.form.on("Pre-Employment Training", {
	refresh(frm) {
		// show Attachment as a required column in the grid
		frm.fields_dict[TARGET_TABLE].grid.toggle_reqd("attachment", true);

		// fill the 7 mandatory trainings on a new form
		if (frm.is_new()) {
			ensure_mandatory_rows(frm);
		}

		// manual fetch, also useful to see the result of the lookup
		frm.add_custom_button(__("Fetch from Visa Processing"), () => safe_load(frm));

		if (frm.doc.status === "Completed" && !frm.doc.sent_to_hr && !frm.is_new()) {
			frm.add_custom_button(
				__("Send to HR"),
				function () {
					frappe.confirm(__("Send the training completion details to all HR users?"), function () {
						frappe.call({
							method: "orion_erp.orion_erp.doctype.pre_employment_training.pre_employment_training.send_to_hr",
							args: { docname: frm.doc.name },
							freeze: true,
							freeze_message: __("Sending..."),
							callback: function (r) {
								if (r.message === "sent") {
									frappe.show_alert({ message: __("Sent to HR"), indicator: "green" });
									frm.reload_doc();
								}
							},
						});
					});
				},
				__("Actions")
			);
		}

		if (frm.is_new()) return;

		frm.add_custom_button(__("Driver Movement"), () => {
			frappe.set_route("query-report", "Driver Movement Report", { driver: frm.doc.name });
		});

		frappe.db
			.get_list("Vehicle Deployment", {
				filters: { driver: frm.doc.name, status: "Mobilized", docstatus: ["<", 2] },
				fields: ["vehicle", "vehicle_type", "customer", "site", "mobilization_date"],
				limit: 1,
			})
			.then((r) => {
				if (!r.length) {
					frm.dashboard.set_headline(__("Free: no active deployment"), "green");
					return;
				}
				const d = r[0];
				frm.dashboard.set_headline(
					`<b>Vehicle:</b> ${d.vehicle} (${d.vehicle_type || "-"}) &nbsp; <b>Client:</b> ${d.customer || "-"} &nbsp; ` +
						`<b>Site:</b> ${d.site || ""} &nbsp; <b>Since:</b> ${frappe.datetime.str_to_user(d.mobilization_date)}`,
					"blue"
				);
			});
	},

	// stop users deleting the mandatory rows
	documents_before_remove(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (MANDATORY_TRAININGS.includes(row.name1)) {
			frappe.throw(__("{0} is a mandatory training and cannot be removed.", [row.name1]));
		}
	},

	// job_applicant(frm) {
	// 	return safe_load(frm);
	// },

	[EMPLOYEE_FIELD](frm) {
		return safe_load(frm);
	},
});