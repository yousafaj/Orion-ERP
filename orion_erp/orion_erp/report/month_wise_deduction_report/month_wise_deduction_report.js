// Copyright (c) 2026, osama.ahmed@deliverydevs.com and contributors
// For license information, please see license.txt

const MONTHS = [
	"January", "February", "March", "April", "May", "June",
	"July", "August", "September", "October", "November", "December",
];

frappe.query_reports["Month Wise Deduction Report"] = {
	filters: [
		{
			fieldname: "month",
			label: __("Month"),
			fieldtype: "Select",
			options: MONTHS.join("\n"),
			default: MONTHS[new Date().getMonth()],
			reqd: 1,
		},
		{
			fieldname: "year",
			label: __("Year"),
			fieldtype: "Select",
			options: [-1, 0, 1].map((n) => new Date().getFullYear() + n).join("\n"),
			default: String(new Date().getFullYear()),
			reqd: 1,
		},
		{
			fieldname: "company",
			label: __("Company"),
			fieldtype: "Link",
			options: "Company",
		},
		{
			fieldname: "department",
			label: __("Department"),
			fieldtype: "Link",
			options: "Department",
		},
		{
			fieldname: "employee",
			label: __("Employee"),
			fieldtype: "Link",
			options: "Employee",
		},
		{
			fieldname: "type",
			label: __("Type"),
			fieldtype: "Select",
			options: "\nDeduction\nEarning",
			default: "Deduction",
		},
		{
			fieldname: "status",
			label: __("Status"),
			fieldtype: "Select",
			options: "\nDeducted\nPending\nCancelled",
		},
	],

	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "status" && data) {
			const color = { Deducted: "green", Pending: "orange", Cancelled: "red" }[data.status];
			if (color) {
				value = `<span class="indicator-pill ${color}">${data.status}</span>`;
			}
		}
		return value;
	},
};