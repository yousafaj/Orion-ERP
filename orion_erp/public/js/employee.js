// let manual_paid_lock_date = null;
// let original_doj = null;
// let is_hr_manager = false;

// // Employee field : possible source field names (checked in Visa Processing, Job Offer, Job Applicant)
// const HIRING_MAP = {
//     date_of_birth: ['custom_dob', 'date_of_birth', 'custom_date_of_birth'],
//     custom_mol_number: ['custom_mol_number', 'mol_number', 'custom_mol_id', 'mol_id'],
//     custom_mol_company_id: ['custom_mol_company_id', 'mol_company_id'],
//     date_of_joining: ['date_of_joining', 'custom_date_of_joining', 'custom_doj', 'joining_date'],
//     custom_nationality: ['nationality', 'custom_applicant_nationality', 'country'],
//     company: ['company', 'custom_company'],
//     custom_sponsor_company: ['custom_permit_company', 'custom_sponsor_company', 'sponsor_company']
// };

// frappe.ui.form.on('Employee', {
//     custom_basic_salary: calculate_total,
//     custom_hra: calculate_total,
//     custom_ot_allowances: calculate_total,
//     custom_food_allowances: calculate_total,
//     custom_transportation_allowances: calculate_total,

//     custom_basic: calculate_total_offered_salary,
//     custom_house_rent_allowances: calculate_total_offered_salary,
//     custom_food_allowances_fa: calculate_total_offered_salary,
//     custom_other_allowances: calculate_total_offered_salary,
//     custom_transportation_allowance: calculate_total_offered_salary,

//     validate(frm) {
//         if (!frm.doc.custom_notice_period) {
//             frm.set_value("custom_notice_period", 0);
//         }
//     },

//     job_applicant(frm) {
//         load_hiring_details(frm, true);
//     },

//     designation: function (frm) {
//         if (frm.doc.designation) {
//             frappe.db.get_value(
//                 "Designation",
//                 frm.doc.designation,
//                 "custom_is_driver",
//                 function (r) {
//                     if (r.custom_is_driver) {
//                         frm.set_df_property("custom_type_of_driving_licence", "hidden", 0);
//                     } else {
//                         frm.set_df_property("custom_type_of_driving_licence", "hidden", 1);
//                         frm.set_value("custom_type_of_driving_licence", "");
//                     }
//                 }
//             );
//         }
//     },

//     setup(frm) {
//         calculate_probation(frm);
//         calculate_total(frm);

//         Object.keys(frm.fields_dict).forEach(fieldname => {
//             let field = frm.fields_dict[fieldname];
//             if (field.df.fieldtype === "Link" && field.df.options === "User") {
//                 frm.set_query(fieldname, function () {
//                     return {
//                         query: "orion_erp.orion_erp.doctype.employee.user_by_employee"
//                     };
//                 });
//             }
//         });

//         if (frm.doc.designation) {
//             frappe.db.get_value(
//                 "Designation",
//                 frm.doc.designation,
//                 "custom_is_driver",
//                 function (r) {
//                     frm.set_df_property(
//                         "custom_type_of_driving_licence",
//                         "hidden",
//                         r.custom_is_driver ? 0 : 1
//                     );
//                 }
//             );
//         }
//     },

//     final_confirmation_date(frm) {
//         calculate_probation(frm);
//     },

//     custom_probation_period(frm) {
//         calculate_probation(frm);
//     },

//     onload: function(frm) {
//         frm.set_query('custom_salary_structure', function() {
//             return { filters: { docstatus: 1 } };
//         });
//     },

//     scheduled_confirmation_date: function(frm) {
//         // Probation Start Date (final_confirmation_date) must always follow the
//         // Date of Joining and never the Offer Letter Date (scheduled_confirmation_date).
//         // Re-assert it from Date of Joining so changing the Offer Letter Date has no effect.
//         set_confirmation_date(frm);
//     },

//     before_attach: function(frm) {
//         if (frm.is_dirty()) {
//             frm.save();
//         }
//     },

//     refresh: function(frm) {
//         frm.add_custom_button(__('Fetch Hiring Details'),
//             () => load_hiring_details(frm, true));
//         if (frm.is_new()) {
//             load_hiring_details(frm, true);
//         }

//         let grid = frm.fields_dict.custom_ticket_allowance_detail.grid;
//         grid.cannot_add_rows = true;
//         grid.cannot_delete_rows = true;

//         setTimeout(() => {
//             grid.wrapper.find('.grid-remove-rows').hide();
//             grid.wrapper.find('.grid-checkbox').hide();
//         }, 100);

//         frm.refresh_field("custom_ticket_allowance_detail");
//         setTimeout(() => {
//             frm.fields_dict.custom_notice_period.$wrapper
//                 .find('.control-input > input')
//                 .attr('readonly', true);
//         }, 500);

//         frm.set_query('custom_salary_structure', function() {
//             return {
//                 filters: {
//                     company: frm.doc.company,
//                     custom_designation: frm.doc.designation,
//                     docstatus: 1
//                 }
//             };
//         });

//         let total =
//             (parseFloat(frm.doc.custom_basic) || 0) +
//             (parseFloat(frm.doc.custom_house_rent_allowances) || 0) +
//             (parseFloat(frm.doc.custom_other_allowances) || 0) +
//             (parseFloat(frm.doc.custom_food_allowances_fa) || 0) +
//             (parseFloat(frm.doc.custom_transportation_allowance) || 0);

//         if (parseFloat(frm.doc.custom_total_salary_as_per_offer_letter || 0) !== total) {
//             frm.doc.custom_total_salary_as_per_offer_letter = total;
//             frm.refresh_field("custom_total_salary_as_per_offer_letter");
//         }

//         set_confirmation_date(frm);
//         set_passport_details(frm);

//         frappe.call({
//             method: "orion_erp.orion_erp.doctype.employee.get_manual_paid_lock_date",
//             callback: function(r) {
//                 manual_paid_lock_date = r.message;
//             }
//         });

//         sort_ticket_allowance(frm);
//         frappe.after_ajax(() => {
//             toggle_salary_structure(frm);
//         });

//         if (!frm.is_new()) {
//             frappe.call({
//                 method: "orion_erp.orion_erp.doctype.employee.can_edit_doj",
//                 args: { employee_name: frm.doc.name },
//                 callback: function(r) {
//                     let result = r.message || {};
//                     is_hr_manager = result.allowed === true;
//                     frm.set_df_property('date_of_joining', 'read_only', is_hr_manager ? 0 : 1);
//                     original_doj = frm.doc.date_of_joining;

//                     if (!is_hr_manager && result.reason === "expired") {
//                         frm.set_df_property('date_of_joining', 'description',
//                             __('DOJ edit period expired on {0}. Only Administrator can change.', [result.expiry_date]));
//                     } else if (is_hr_manager) {
//                         frm.set_df_property('date_of_joining', 'description', '');
//                     }
//                 }
//             });
//         }
//     },

//     custom_salary_structure: function(frm) {
//         toggle_salary_structure(frm);
//     },

//     date_of_joining: function(frm) {
//         if (!frm.is_new() && frm.doc.date_of_joining && original_doj &&
//             frm.doc.date_of_joining !== original_doj && is_hr_manager) {
//             show_doj_change_dialog(frm);
//         } else {
//             set_confirmation_date(frm);
//             calculate_probation(frm);
//             toggle_salary_structure(frm);
//         }
//     },

//     salary_mode: function(frm) {
//         if (frm.doc.salary_mode === "C3 Pay") {
//             frappe.db.get_single_value('Orion Settings', 'default_bank_name_for_c3_pay')
//                 .then(value => {
//                     if (value) {
//                         frm.set_value('bank_name', value);
//                     }
//                 });
//         }
//     }
// });

// // ---- Fetch from Job Applicant, Job Offer and Visa Processing ----

// function latest_record(doctype, applicant) {
//     return latest_doc(doctype, { job_applicant: applicant });
// }

// function latest_offer(filters) {
//     return latest_doc('Job Offer', filters);
// }

// async function latest_doc(doctype, filters) {
//     const rows = await frappe.db.get_list(doctype, {
//         filters: { ...filters, docstatus: ['!=', 2] },
//         fields: ['name'],
//         order_by: 'docstatus desc, creation desc',
//         limit: 1
//     });
//     return rows.length ? frappe.db.get_doc(doctype, rows[0].name) : {};
// }

// // Finds the Job Offer by applicant, then by passport number, then by email
// // (the same person can have two Job Applicant records)
// async function find_offer(frm, id, app, visa) {
//     const offer = await latest_record('Job Offer', id);
//     if (offer.name) return offer;

//     const passport_row = [...(visa.certificates || []), ...(frm.doc.custom_certificates || [])]
//         .find(r => r.certification_name === 'Passport' && r.reference_no);

//     if (passport_row) {
//         const match = await latest_offer({ custom_passport_no: passport_row.reference_no.trim() });
//         if (match.name) return other_applicant_alert(match);
//     }

//     const email = (app.email_id || '').trim().toLowerCase();
//     if (email) {
//         const others = await frappe.db.get_list('Job Applicant', {
//             filters: { email_id: ['like', `%${email}%`] },
//             fields: ['name', 'email_id'],
//             limit: 20
//         });
//         for (const other of others) {
//             if ((other.email_id || '').trim().toLowerCase() !== email) continue;
//             const match = await latest_record('Job Offer', other.name);
//             if (match.name) return other_applicant_alert(match);
//         }
//     }

//     frappe.show_alert({
//         message: __('No Job Offer found for applicant {0}', [id]),
//         indicator: 'red'
//     }, 10);
//     return offer;
// }

// function other_applicant_alert(offer) {
//     frappe.show_alert({
//         message: __('Job Offer {0} is under another applicant record: {1}',
//             [offer.name, offer.job_applicant]),
//         indicator: 'orange'
//     }, 10);
//     return offer;
// }

// function first_value(docs, fields) {
//     for (const doc of docs) {
//         for (const f of fields) {
//             if (doc[f]) return doc[f];
//         }
//     }
// }

// async function load_hiring_details(frm, overwrite) {
//     const id = frm.doc.job_applicant || frm.doc.custom_source_of_the_hiring;
//     if (!id || frm.loading_details) return;
//     frm.loading_details = true;

//     try {
//         if (!(await frappe.db.exists('Job Applicant', id))) return;

//         const app = await frappe.db.get_doc('Job Applicant', id);
//         const visa = await latest_record('Visa Processing', id);
//         const offer = await find_offer(frm, id, app, visa);
//         const docs = [visa, offer, app];

//         const fill = async (field, value) => {
//             if (value && (overwrite || !frm.doc[field]) && frm.doc[field] !== value) {
//                 await frm.set_value(field, value);
//             }
//         };

//         await fill('job_applicant', id);
//         await fill('custom_job_offer', offer.name);
//         await fill('custom_visa_processing', visa.name);

//         for (const [field, sources] of Object.entries(HIRING_MAP)) {
//             // Date of Joining of a saved employee is changed only by hand
//             if (field === 'date_of_joining' && !frm.is_new() && frm.doc.date_of_joining) {
//                 continue;
//             }
//             const value = first_value(docs, sources);
//             if (field === 'custom_nationality' && value
//                     && !(await frappe.db.exists('Nationality', value))) {
//                 continue;
//             }
//             await fill(field, value);
//         }

//         // These two come only from Visa Processing
//         await fill('custom_department_of_working_company', visa.department);
//         if (['In', 'Out'].includes(visa.current_passport_location)) {
//             await fill('custom_passport_in_and_out', visa.current_passport_location);
//         }

//         const category = first_value(docs, ['staff_category', 'custom_staff_category']);
//         if (category) {
//             await fill('custom_employee_category',
//                 /non/i.test(category) ? 'Non-Office' : 'Office');
//         }

//         // MOL Company ID from the sponsor company's abbreviation (OIFM, OEST, OBR)
//         if (!first_value(docs, HIRING_MAP.custom_mol_company_id) && frm.doc.custom_sponsor_company) {
//             const r = await frappe.db.get_value('Company', frm.doc.custom_sponsor_company, 'abbr');
//             const options = frm.fields_dict.custom_mol_company_id.df.options.split('\n');
//             await fill('custom_mol_company_id',
//                 options.find(o => r.message?.abbr && o.startsWith(r.message.abbr + ' ')));
//         }

//         await fill('first_name', frm.doc.first_name || app.applicant_name);
//         await fill('personal_email', app.email_id);
//         await fill('designation', offer.designation || app.designation);
//         await fill('scheduled_confirmation_date', offer.offer_date);

//         copy_rows(frm, 'custom_job_offer_terms',
//             visa.job_offer_terms?.length ? visa.job_offer_terms : offer.offer_terms,
//             'offer_term', ['offer_term', 'value', 'custom_contract_salary']);

//         copy_rows(frm, 'custom_certificates',
//             visa.certificates?.length ? visa.certificates : offer.custom_certificates,
//             'certification_name',
//             ['certification_name', 'attachment', 'status',
//              'reference_no', 'date_of_issue', 'date_of_expiry']);
//     } finally {
//         frm.loading_details = false;
//     }
// }

// // Copies child rows only when the Employee table is still empty
// function copy_rows(frm, table, rows, key, fields) {
//     if (!rows?.length || (frm.doc[table] || []).some(r => r[key])) return;

//     frm.clear_table(table);
//     rows.forEach(row => {
//         const child = frm.add_child(table);
//         fields.forEach(f => child[f] = row[f]);
//     });
//     frm.refresh_field(table);
//     frm.dirty();
// }

// function show_doj_change_dialog(frm) {
//     frappe.call({
//         method: "orion_erp.orion_erp.doctype.employee.get_active_leave_allocations_for_employee",
//         args: { employee: frm.doc.name },
//         callback: function(r) {
//             let alloc_count = (r.message && r.message.allocations) || 0;
//             let lpa_count = (r.message && r.message.leave_policy_assignments) || 0;

//             let warning_html = '<div style="padding:12px;background:#fff3e0;border:1px solid #ffcc80;border-radius:4px;margin-bottom:8px;">';
//             warning_html += '<b style="font-size:14px;">Date of Joining Change</b><br><br>';
//             warning_html += 'Changing the Date of Joining will:<br><br>';

//             if (alloc_count > 0) {
//                 warning_html += '• Cancel <b>' + alloc_count + '</b> active non-expired Leave Allocation(s).<br>';
//             }
//             if (lpa_count > 0) {
//                 warning_html += '• Cancel <b>' + lpa_count + '</b> active non-expired Leave Policy Assignment(s).<br>';
//             }
//             if (alloc_count === 0 && lpa_count === 0) {
//                 warning_html += '• No active non-expired Leave Allocations or Leave Policy Assignments found.<br>';
//             }

//             warning_html += '• Re-create accrual leave allocations for each completed month based on the new DOJ.<br>';
//             warning_html += '• Re-create Leave Policy Assignment with correct dates for the new DOJ period.<br>';
//             warning_html += '• Correct current year ticket allowance dates to align with the new DOJ.<br>';
//             warning_html += '</div>';

//             let dialog = new frappe.ui.Dialog({
//                 title: __('Confirm Date of Joining Change'),
//                 minimizable: false,
//                 fields: [
//                     {
//                         fieldname: 'warning_html',
//                         fieldtype: 'HTML',
//                         options: warning_html
//                     }
//                 ],
//                 primary_action_label: __('Confirm'),
//                 primary_action: function() {
//                     dialog.hide();
//                     set_confirmation_date(frm);
//                     calculate_probation(frm);
//                     frappe.dom.freeze(__('Saving...'));
//                     frm.save().then(function() {
//                         frappe.dom.unfreeze();
//                         frappe.show_alert({message: __('Date of Joining updated successfully'), indicator: 'green'});
//                     }, function(err) {
//                         frappe.dom.unfreeze();
//                         let msg = (err && err.message) || __('Failed to save. Please check the form for errors.');
//                         frappe.msgprint({title: __('Error'), indicator: 'red', message: msg});
//                         frm.reload_doc();
//                     });
//                 },
//                 secondary_action_label: __('Cancel'),
//                 secondary_action: function() {
//                     frm.set_value('date_of_joining', original_doj);
//                     dialog.hide();
//                 }
//             });

//             dialog.$wrapper.find('.modal-header .close').on('click', function() {
//                 frm.set_value('date_of_joining', original_doj);
//                 dialog.hide();
//             });

//             dialog.show();
//         }
//     });
// }

// function toggle_salary_structure(frm) {
//     if (!frm.doc.name || !frm.doc.date_of_joining) return;

//     frappe.call({
//         method: "orion_erp.orion_erp.doctype.employee.check_salary_structure_assignment",
//         args: {
//             employee: frm.doc.name,
//             doj: frm.doc.date_of_joining
//         },
//         callback: function(r) {
//             if (r.message) {
//                 frm.set_df_property('custom_salary_structure', 'read_only', 1);
//             } else {
//                 frm.set_df_property('custom_salary_structure', 'read_only', 0);
//             }
//         }
//     });
// }

// function toggle_salary_structure_readonly(frm) {
//     if (frm.doc.custom_salary_structure && !frm.is_new()) {
//         frm.set_df_property('custom_salary_structure', 'read_only', 1);
//     }
// }

// function set_passport_details(frm) {
//     if (!frm.doc.custom_certificates) return;

//     let passport_row = frm.doc.custom_certificates.find(row =>
//         row.certification_name === "Passport no"
//     );

//     if (passport_row) {
//         if (frm.doc.passport_number !== passport_row.reference_no) {
//             frm.doc.passport_number = passport_row.reference_no;
//             frm.refresh_field("passport_number");
//         }
//         if (frm.doc.date_of_issue !== passport_row.date_of_issue) {
//             frm.doc.date_of_issue = passport_row.date_of_issue;
//             frm.refresh_field("date_of_issue");
//         }
//         if (frm.doc.valid_upto !== passport_row.date_of_expiry) {
//             frm.doc.valid_upto = passport_row.date_of_expiry;
//             frm.refresh_field("valid_upto");
//         }
//     }
// }

// function set_confirmation_date(frm) {
//     if (frm.doc.date_of_joining && frm.doc.final_confirmation_date !== frm.doc.date_of_joining) {
//         frm.doc.final_confirmation_date = frm.doc.date_of_joining;
//         frm.refresh_field("final_confirmation_date");
//     }
// }

// function calculate_probation(frm) {
//     if (frm.doc.date_of_joining && frm.doc.custom_probation_period) {
//         let end_date = frappe.datetime.add_months(
//             frm.doc.date_of_joining,
//             frm.doc.custom_probation_period
//         );
//         if (frm.doc.custom_probation_end_date !== end_date) {
//             frm.doc.custom_probation_end_date = end_date;
//             frm.refresh_field("custom_probation_end_date");
//         }
//     }
// }

// function calculate_total(frm) {
//     let total =
//         (parseInt(frm.doc.custom_basic_salary) || 0) +
//         (parseInt(frm.doc.custom_hra) || 0) +
//         (parseInt(frm.doc.custom_ot_allowances) || 0) +
//         (parseInt(frm.doc.custom_food_allowances) || 0) +
//         (parseInt(frm.doc.custom_transportation_allowances) || 0);

//     if (frm.doc.custom_total_salary !== total) {
//         frm.doc.custom_total_salary = total;
//         frm.refresh_field("custom_total_salary");
//     }
// }

// function calculate_total_offered_salary(frm) {
//     let total =
//         (parseInt(frm.doc.custom_basic) || 0) +
//         (parseInt(frm.doc.custom_house_rent_allowances) || 0) +
//         (parseInt(frm.doc.custom_other_allowances) || 0) +
//         (parseInt(frm.doc.custom_food_allowances_fa) || 0) +
//         (parseInt(frm.doc.custom_transportation_allowance) || 0);

//     if (parseFloat(frm.doc.custom_total_salary_as_per_offer_letter || 0) !== total) {
//         frm.doc.custom_total_salary_as_per_offer_letter = total;
//         frm.refresh_field("custom_total_salary_as_per_offer_letter");
//     }
// }

// function lock_manual_paid(frm) {
//     if (!frm.doc.manual_paid_check_read_only_date) return;

//     let lock_date = frappe.datetime.str_to_obj(frm.doc.manual_paid_check_read_only_date);
//     let grid = frm.fields_dict.custom_ticket_allowance_detail.grid;

//     grid.grid_rows.forEach(row => {
//         if (!row.doc.from) return;
//         let row_from = frappe.datetime.str_to_obj(row.doc.from);
//         if (row_from >= lock_date) {
//             row.toggle_editable("manual_paid", false);
//         } else {
//             row.toggle_editable("manual_paid", true);
//         }
//     });
// }

// frappe.ui.form.on('Ticket Allowance Detail', {
//     form_render(frm, cdt, cdn) {
//         if (!manual_paid_lock_date) return;

//         let row = locals[cdt][cdn];
//         if (!row.from_date) return;

//         let lock_dt = frappe.datetime.str_to_obj(manual_paid_lock_date);
//         let row_from = frappe.datetime.str_to_obj(row.from_date);

//         if (row_from >= lock_dt) {
//             frm.fields_dict.custom_ticket_allowance_detail
//                 .grid.grid_rows_by_docname[cdn]
//                 .toggle_editable("manual_paid", false);
//         } else {
//             frm.fields_dict.custom_ticket_allowance_detail
//                 .grid.grid_rows_by_docname[cdn]
//                 .toggle_editable("manual_paid", true);
//         }
//     }
// });

// function sort_ticket_allowance(frm) {
//     if (!frm.doc.custom_ticket_allowance_detail) return;

//     frm.doc.custom_ticket_allowance_detail.sort(function(a, b) {
//         return new Date(a.from_date) - new Date(b.from_date);
//     });

//     frm.refresh_field("custom_ticket_allowance_detail");
// }

// frappe.ui.form.on("Ticket Allowance Detail", {
//     form_render(frm, cdt, cdn) {
//         setTimeout(() => {
//             $('.grid-delete-row').hide();
//             $('.grid-insert-row-below').hide();
//             $('.grid-insert-row').hide();
//         }, 100);

//         let row = locals[cdt][cdn];
//         if (!row.references_data) return;

//         setTimeout(() => {
//             let grid_row = frm.fields_dict
//                 .custom_ticket_allowance_detail
//                 .grid
//                 .grid_rows_by_docname[cdn];

//             if (!grid_row || !grid_row.grid_form) return;

//             let field = grid_row.grid_form.fields_dict.references;
//             if (!field) return;

//             field.$wrapper.html(row.references_data);
//         }, 200);
//     },

//     amount(frm, cdt, cdn) {
//         let row = locals[cdt][cdn];

//         if (flt(row.amount) < flt(row.paid_amount)) {
//             frappe.throw(__("Amount cannot be less than Paid Amount"));
//         }

//         row.outstanding_amount = Math.max(
//             0,
//             flt(row.amount) - flt(row.paid_amount)
//         );

//         refresh_field("custom_ticket_allowance_detail");
//     }
// });



let manual_paid_lock_date = null;
let original_doj = null;
let is_hr_manager = false;

// Employee table fieldname that holds the confidential certificates.
// CHANGE THIS to the real fieldname of the table on the Employee doctype.
const CONFIDENTIAL_TABLE = 'custom_confidential_certificates';

// Employee field : possible source field names (checked in Visa Processing, Job Offer, Job Applicant)
const HIRING_MAP = {
    date_of_birth: ['custom_dob', 'date_of_birth', 'custom_date_of_birth'],
    custom_mol_number: ['custom_mol_number', 'mol_number', 'custom_mol_id', 'mol_id'],
    custom_mol_company_id: ['custom_mol_company_id', 'mol_company_id'],
    date_of_joining: ['date_of_joining', 'custom_date_of_joining', 'custom_doj', 'joining_date'],
    custom_nationality: ['nationality', 'custom_applicant_nationality', 'country'],
    company: ['company', 'custom_company'],
    custom_sponsor_company: ['custom_permit_company', 'custom_sponsor_company', 'sponsor_company']
};

frappe.ui.form.on('Employee', {
    custom_basic_salary: calculate_total,
    custom_hra: calculate_total,
    custom_ot_allowances: calculate_total,
    custom_food_allowances: calculate_total,
    custom_transportation_allowances: calculate_total,

    custom_basic: calculate_total_offered_salary,
    custom_house_rent_allowances: calculate_total_offered_salary,
    custom_food_allowances_fa: calculate_total_offered_salary,
    custom_other_allowances: calculate_total_offered_salary,
    custom_transportation_allowance: calculate_total_offered_salary,

    validate(frm) {
        if (!frm.doc.custom_notice_period) {
            frm.set_value("custom_notice_period", 0);
        }
    },

    job_applicant(frm) {
        load_hiring_details(frm, true);
    },

    designation: function (frm) {
        if (frm.doc.designation) {
            frappe.db.get_value(
                "Designation",
                frm.doc.designation,
                "custom_is_driver",
                function (r) {
                    if (r.custom_is_driver) {
                        frm.set_df_property("custom_type_of_driving_licence", "hidden", 0);
                    } else {
                        frm.set_df_property("custom_type_of_driving_licence", "hidden", 1);
                        frm.set_value("custom_type_of_driving_licence", "");
                    }
                }
            );
        }
    },

    setup(frm) {
        calculate_probation(frm);
        calculate_total(frm);

        Object.keys(frm.fields_dict).forEach(fieldname => {
            let field = frm.fields_dict[fieldname];
            if (field.df.fieldtype === "Link" && field.df.options === "User") {
                frm.set_query(fieldname, function () {
                    return {
                        query: "orion_erp.orion_erp.doctype.employee.user_by_employee"
                    };
                });
            }
        });

        if (frm.doc.designation) {
            frappe.db.get_value(
                "Designation",
                frm.doc.designation,
                "custom_is_driver",
                function (r) {
                    frm.set_df_property(
                        "custom_type_of_driving_licence",
                        "hidden",
                        r.custom_is_driver ? 0 : 1
                    );
                }
            );
        }
    },

    
    final_confirmation_date(frm) {
        calculate_probation(frm);
    },

    custom_probation_period(frm) {
        calculate_probation(frm);
    },

    onload: function(frm) {
        frm.set_query('custom_salary_structure', function() {
            return { filters: { docstatus: 1 } };
        });
    },

    scheduled_confirmation_date: function(frm) {
        // Probation Start Date (final_confirmation_date) must always follow the
        // Date of Joining and never the Offer Letter Date (scheduled_confirmation_date).
        // Re-assert it from Date of Joining so changing the Offer Letter Date has no effect.
        set_confirmation_date(frm);
    },

    before_attach: function(frm) {
        if (frm.is_dirty()) {
            frm.save();
        }
    },

    refresh: function(frm) {


        


        const hide_for = [
            "elizabeth@oriongroup.ae",
            "jayshree@oriongroup.ae"
        ];

        // Hide only for these two users, and only after the record is saved
        const hide = !frm.is_new() && hide_for.includes(frappe.session.user);

        frm.set_df_property("custom_job_offer_terms", "hidden", hide ? 1 : 0);
        frm.set_df_property("custom_additional_allowance", "hidden", hide ? 1 : 0);





        frm.add_custom_button(__('Fetch Hiring Details'),
            () => load_hiring_details(frm, true));
        if (frm.is_new()) {
            load_hiring_details(frm, true);
        }

        let grid = frm.fields_dict.custom_ticket_allowance_detail.grid;
        grid.cannot_add_rows = true;
        grid.cannot_delete_rows = true;

        setTimeout(() => {
            grid.wrapper.find('.grid-remove-rows').hide();
            grid.wrapper.find('.grid-checkbox').hide();
        }, 100);

        frm.refresh_field("custom_ticket_allowance_detail");
        setTimeout(() => {
            frm.fields_dict.custom_notice_period.$wrapper
                .find('.control-input > input')
                .attr('readonly', true);
        }, 500);

        // frm.set_query('custom_salary_structure', function() {
        //     return {
        //         filters: {
        //             company: frm.doc.company,
        //             custom_designation: frm.doc.designation,
        //             docstatus: 1
        //         }
        //     };
        // });

                frm.set_query('custom_salary_structure', function() {
            return {
                filters: {
                    company: frm.doc.company,
                    docstatus: 1,
                    is_active: 'Yes'
                }
            };
        });

        let total =
            (parseFloat(frm.doc.custom_basic) || 0) +
            (parseFloat(frm.doc.custom_house_rent_allowances) || 0) +
            (parseFloat(frm.doc.custom_other_allowances) || 0) +
            (parseFloat(frm.doc.custom_food_allowances_fa) || 0) +
            (parseFloat(frm.doc.custom_transportation_allowance) || 0);

        if (parseFloat(frm.doc.custom_total_salary_as_per_offer_letter || 0) !== total) {
            frm.doc.custom_total_salary_as_per_offer_letter = total;
            frm.refresh_field("custom_total_salary_as_per_offer_letter");
        }

        set_confirmation_date(frm);
        set_passport_details(frm);

        frappe.call({
            method: "orion_erp.orion_erp.doctype.employee.get_manual_paid_lock_date",
            callback: function(r) {
                manual_paid_lock_date = r.message;
            }
        });

        sort_ticket_allowance(frm);
        frappe.after_ajax(() => {
            toggle_salary_structure(frm);
        });

        if (!frm.is_new()) {
            frappe.call({
                method: "orion_erp.orion_erp.doctype.employee.can_edit_doj",
                args: { employee_name: frm.doc.name },
                callback: function(r) {
                    let result = r.message || {};
                    is_hr_manager = result.allowed === true;
                    frm.set_df_property('date_of_joining', 'read_only', is_hr_manager ? 0 : 1);
                    original_doj = frm.doc.date_of_joining;

                    if (!is_hr_manager && result.reason === "expired") {
                        frm.set_df_property('date_of_joining', 'description',
                            __('DOJ edit period expired on {0}. Only Administrator can change.', [result.expiry_date]));
                    } else if (is_hr_manager) {
                        frm.set_df_property('date_of_joining', 'description', '');
                    }
                }
            });
        }
    },

    custom_salary_structure: function(frm) {
        toggle_salary_structure(frm);
    },

    date_of_joining: function(frm) {
        if (!frm.is_new() && frm.doc.date_of_joining && original_doj &&
            frm.doc.date_of_joining !== original_doj && is_hr_manager) {
            show_doj_change_dialog(frm);
        } else {
            set_confirmation_date(frm);
            calculate_probation(frm);
            toggle_salary_structure(frm);
        }
    },

    salary_mode: function(frm) {
        if (frm.doc.salary_mode === "C3 Pay") {
            frappe.db.get_single_value('Orion Settings', 'default_bank_name_for_c3_pay')
                .then(value => {
                    if (value) {
                        frm.set_value('bank_name', value);
                    }
                });
        }
    }
});

// ---- Fetch from Job Applicant, Job Offer and Visa Processing ----

function latest_record(doctype, applicant) {
    return latest_doc(doctype, { job_applicant: applicant });
}

function latest_offer(filters) {
    return latest_doc('Job Offer', filters);
}

async function latest_doc(doctype, filters) {
    const rows = await frappe.db.get_list(doctype, {
        filters: { ...filters, docstatus: ['!=', 2] },
        fields: ['name'],
        order_by: 'docstatus desc, creation desc',
        limit: 1
    });
    return rows.length ? frappe.db.get_doc(doctype, rows[0].name) : {};
}

// Finds the Job Offer by applicant, then by passport number, then by email
// (the same person can have two Job Applicant records)
async function find_offer(frm, id, app, visa) {
    const offer = await latest_record('Job Offer', id);
    if (offer.name) return offer;

    const passport_row = [...(visa.certificates || []), ...(frm.doc.custom_certificates || [])]
        .find(r => r.certification_name === 'Passport' && r.reference_no);

    if (passport_row) {
        const match = await latest_offer({ custom_passport_no: passport_row.reference_no.trim() });
        if (match.name) return other_applicant_alert(match);
    }

    const email = (app.email_id || '').trim().toLowerCase();
    if (email) {
        const others = await frappe.db.get_list('Job Applicant', {
            filters: { email_id: ['like', `%${email}%`] },
            fields: ['name', 'email_id'],
            limit: 20
        });
        for (const other of others) {
            if ((other.email_id || '').trim().toLowerCase() !== email) continue;
            const match = await latest_record('Job Offer', other.name);
            if (match.name) return other_applicant_alert(match);
        }
    }

    frappe.show_alert({
        message: __('No Job Offer found for applicant {0}', [id]),
        indicator: 'red'
    }, 10);
    return offer;
}

function other_applicant_alert(offer) {
    frappe.show_alert({
        message: __('Job Offer {0} is under another applicant record: {1}',
            [offer.name, offer.job_applicant]),
        indicator: 'orange'
    }, 10);
    return offer;
}

function first_value(docs, fields) {
    for (const doc of docs) {
        for (const f of fields) {
            if (doc[f]) return doc[f];
        }
    }
}

async function load_hiring_details(frm, overwrite) {
    const id = frm.doc.job_applicant || frm.doc.custom_source_of_the_hiring;
    if (!id || frm.loading_details) return;
    frm.loading_details = true;

    try {
        if (!(await frappe.db.exists('Job Applicant', id))) return;

        const app = await frappe.db.get_doc('Job Applicant', id);
        const visa = await latest_record('Visa Processing', id);
        const offer = await find_offer(frm, id, app, visa);
        const docs = [visa, offer, app];

        const fill = async (field, value) => {
            if (value && (overwrite || !frm.doc[field]) && frm.doc[field] !== value) {
                await frm.set_value(field, value);
            }
        };

        await fill('job_applicant', id);
        await fill('custom_job_offer', offer.name);
        await fill('custom_visa_processing', visa.name);

        for (const [field, sources] of Object.entries(HIRING_MAP)) {
            // Date of Joining of a saved employee is changed only by hand
            if (field === 'date_of_joining' && !frm.is_new() && frm.doc.date_of_joining) {
                continue;
            }
            const value = first_value(docs, sources);
            if (field === 'custom_nationality' && value
                    && !(await frappe.db.exists('Nationality', value))) {
                continue;
            }
            await fill(field, value);
        }

        // These two come only from Visa Processing
        await fill('custom_department_of_working_company', visa.department);
        if (['In', 'Out'].includes(visa.current_passport_location)) {
            await fill('custom_passport_in_and_out', visa.current_passport_location);
        }

        const category = first_value(docs, ['staff_category', 'custom_staff_category']);
        if (category) {
            await fill('custom_employee_category',
                /non/i.test(category) ? 'Non-Office' : 'Office');
        }

        // MOL Company ID from the sponsor company's abbreviation (OIFM, OEST, OBR)
        if (!first_value(docs, HIRING_MAP.custom_mol_company_id) && frm.doc.custom_sponsor_company) {
            const r = await frappe.db.get_value('Company', frm.doc.custom_sponsor_company, 'abbr');
            const options = frm.fields_dict.custom_mol_company_id.df.options.split('\n');
            await fill('custom_mol_company_id',
                options.find(o => r.message?.abbr && o.startsWith(r.message.abbr + ' ')));
        }

        await fill('first_name', frm.doc.first_name || app.applicant_name);
        await fill('personal_email', app.email_id);
        await fill('designation', offer.designation || app.designation);
        await fill('scheduled_confirmation_date', offer.offer_date);

        copy_rows(frm, 'custom_job_offer_terms',
            visa.job_offer_terms?.length ? visa.job_offer_terms : offer.offer_terms,
            'offer_term', ['offer_term', 'value', 'custom_contract_salary']);

        copy_rows(frm, 'custom_certificates',
            visa.certificates?.length ? visa.certificates : offer.custom_certificates,
            'certification_name',
            ['certification_name', 'attachment', 'status',
             'reference_no', 'date_of_issue', 'date_of_expiry']);

        // Confidential Certificates: Visa Processing table_euhb -> Employee table.
        // No field list is given, so every field whose name exists on both child
        // doctypes (name1, attachment, issued date, expiry date ...) is copied.
        copy_rows(frm, CONFIDENTIAL_TABLE, visa.table_euhb, 'name1');


        // Additional Allowance: Visa Processing -> Employee (falls back to the Job Offer)
        copy_rows(frm, 'custom_additional_allowance',
            visa.custom_additional_allowance?.length
                ? visa.custom_additional_allowance
                : offer.custom_additional_allowance,
            'particular');

        // Passport details come from the certificates table, so refresh them
        set_passport_details(frm);
    } finally {
        frm.loading_details = false;
    }
}

const STANDARD_CHILD_FIELDS = new Set([
    'name', 'owner', 'creation', 'modified', 'modified_by',
    'docstatus', 'idx', 'parent', 'parentfield', 'parenttype', 'doctype'
]);

// Copies child rows only when the Employee table is still empty.
// If `fields` is omitted, all fields that exist in the Employee child doctype
// are copied from the source row (same fieldname on both sides).
function copy_rows(frm, table, rows, key, fields) {
    if (!rows?.length) return;

    const df = frm.fields_dict[table]?.df;
    if (!df) {
        console.warn(`copy_rows: table field "${table}" not found on Employee`);
        return;
    }

    if ((frm.doc[table] || []).some(r => r[key])) return;

    let target_fields = fields;
    if (!target_fields) {
        target_fields = frappe.get_meta(df.options).fields
            .map(f => f.fieldname)
            .filter(f => f && !STANDARD_CHILD_FIELDS.has(f));
    }

    frm.clear_table(table);
    rows.forEach(row => {
        const child = frm.add_child(table);
        target_fields.forEach(f => {
            if (row[f] !== undefined) child[f] = row[f];
        });
    });
    frm.refresh_field(table);
    frm.dirty();
}

function show_doj_change_dialog(frm) {
    frappe.call({
        method: "orion_erp.orion_erp.doctype.employee.get_active_leave_allocations_for_employee",
        args: { employee: frm.doc.name },
        callback: function(r) {
            let alloc_count = (r.message && r.message.allocations) || 0;
            let lpa_count = (r.message && r.message.leave_policy_assignments) || 0;

            let warning_html = '<div style="padding:12px;background:#fff3e0;border:1px solid #ffcc80;border-radius:4px;margin-bottom:8px;">';
            warning_html += '<b style="font-size:14px;">Date of Joining Change</b><br><br>';
            warning_html += 'Changing the Date of Joining will:<br><br>';

            if (alloc_count > 0) {
                warning_html += '• Cancel <b>' + alloc_count + '</b> active non-expired Leave Allocation(s).<br>';
            }
            if (lpa_count > 0) {
                warning_html += '• Cancel <b>' + lpa_count + '</b> active non-expired Leave Policy Assignment(s).<br>';
            }
            if (alloc_count === 0 && lpa_count === 0) {
                warning_html += '• No active non-expired Leave Allocations or Leave Policy Assignments found.<br>';
            }

            warning_html += '• Re-create accrual leave allocations for each completed month based on the new DOJ.<br>';
            warning_html += '• Re-create Leave Policy Assignment with correct dates for the new DOJ period.<br>';
            warning_html += '• Correct current year ticket allowance dates to align with the new DOJ.<br>';
            warning_html += '</div>';

            let dialog = new frappe.ui.Dialog({
                title: __('Confirm Date of Joining Change'),
                minimizable: false,
                fields: [
                    {
                        fieldname: 'warning_html',
                        fieldtype: 'HTML',
                        options: warning_html
                    }
                ],
                primary_action_label: __('Confirm'),
                primary_action: function() {
                    dialog.hide();
                    set_confirmation_date(frm);
                    calculate_probation(frm);
                    frappe.dom.freeze(__('Saving...'));
                    frm.save().then(function() {
                        frappe.dom.unfreeze();
                        frappe.show_alert({message: __('Date of Joining updated successfully'), indicator: 'green'});
                    }, function(err) {
                        frappe.dom.unfreeze();
                        let msg = (err && err.message) || __('Failed to save. Please check the form for errors.');
                        frappe.msgprint({title: __('Error'), indicator: 'red', message: msg});
                        frm.reload_doc();
                    });
                },
                secondary_action_label: __('Cancel'),
                secondary_action: function() {
                    frm.set_value('date_of_joining', original_doj);
                    dialog.hide();
                }
            });

            dialog.$wrapper.find('.modal-header .close').on('click', function() {
                frm.set_value('date_of_joining', original_doj);
                dialog.hide();
            });

            dialog.show();
        }
    });
}

function toggle_salary_structure(frm) {
    if (!frm.doc.name || !frm.doc.date_of_joining) return;

    frappe.call({
        method: "orion_erp.orion_erp.doctype.employee.check_salary_structure_assignment",
        args: {
            employee: frm.doc.name,
            doj: frm.doc.date_of_joining
        },
        callback: function(r) {
            if (r.message) {
                frm.set_df_property('custom_salary_structure', 'read_only', 1);
            } else {
                frm.set_df_property('custom_salary_structure', 'read_only', 0);
            }
        }
    });
}

function toggle_salary_structure_readonly(frm) {
    if (frm.doc.custom_salary_structure && !frm.is_new()) {
        frm.set_df_property('custom_salary_structure', 'read_only', 1);
    }
}

function set_passport_details(frm) {
    if (!frm.doc.custom_certificates) return;

    // Visa Processing uses "Passport"; older records may use "Passport no"
    let passport_row = frm.doc.custom_certificates.find(row =>
        ["Passport", "Passport no"].includes(row.certification_name)
    );

    if (passport_row) {
        if (frm.doc.passport_number !== passport_row.reference_no) {
            frm.doc.passport_number = passport_row.reference_no;
            frm.refresh_field("passport_number");
        }
        if (frm.doc.date_of_issue !== passport_row.date_of_issue) {
            frm.doc.date_of_issue = passport_row.date_of_issue;
            frm.refresh_field("date_of_issue");
        }
        if (frm.doc.valid_upto !== passport_row.date_of_expiry) {
            frm.doc.valid_upto = passport_row.date_of_expiry;
            frm.refresh_field("valid_upto");
        }
    }
}

function set_confirmation_date(frm) {
    if (frm.doc.date_of_joining && frm.doc.final_confirmation_date !== frm.doc.date_of_joining) {
        frm.doc.final_confirmation_date = frm.doc.date_of_joining;
        frm.refresh_field("final_confirmation_date");
    }
}

function calculate_probation(frm) {
    if (frm.doc.date_of_joining && frm.doc.custom_probation_period) {
        let end_date = frappe.datetime.add_months(
            frm.doc.date_of_joining,
            frm.doc.custom_probation_period
        );
        if (frm.doc.custom_probation_end_date !== end_date) {
            frm.doc.custom_probation_end_date = end_date;
            frm.refresh_field("custom_probation_end_date");
        }
    }
}

function calculate_total(frm) {
    let total =
        (parseInt(frm.doc.custom_basic_salary) || 0) +
        (parseInt(frm.doc.custom_hra) || 0) +
        (parseInt(frm.doc.custom_ot_allowances) || 0) +
        (parseInt(frm.doc.custom_food_allowances) || 0) +
        (parseInt(frm.doc.custom_transportation_allowances) || 0);

    if (frm.doc.custom_total_salary !== total) {
        frm.doc.custom_total_salary = total;
        frm.refresh_field("custom_total_salary");
    }
}

function calculate_total_offered_salary(frm) {
    let total =
        (parseInt(frm.doc.custom_basic) || 0) +
        (parseInt(frm.doc.custom_house_rent_allowances) || 0) +
        (parseInt(frm.doc.custom_other_allowances) || 0) +
        (parseInt(frm.doc.custom_food_allowances_fa) || 0) +
        (parseInt(frm.doc.custom_transportation_allowance) || 0);

    if (parseFloat(frm.doc.custom_total_salary_as_per_offer_letter || 0) !== total) {
        frm.doc.custom_total_salary_as_per_offer_letter = total;
        frm.refresh_field("custom_total_salary_as_per_offer_letter");
    }
}

function lock_manual_paid(frm) {
    if (!frm.doc.manual_paid_check_read_only_date) return;

    let lock_date = frappe.datetime.str_to_obj(frm.doc.manual_paid_check_read_only_date);
    let grid = frm.fields_dict.custom_ticket_allowance_detail.grid;

    grid.grid_rows.forEach(row => {
        if (!row.doc.from) return;
        let row_from = frappe.datetime.str_to_obj(row.doc.from);
        if (row_from >= lock_date) {
            row.toggle_editable("manual_paid", false);
        } else {
            row.toggle_editable("manual_paid", true);
        }
    });
}

frappe.ui.form.on('Ticket Allowance Detail', {
    form_render(frm, cdt, cdn) {
        if (!manual_paid_lock_date) return;

        let row = locals[cdt][cdn];
        if (!row.from_date) return;

        let lock_dt = frappe.datetime.str_to_obj(manual_paid_lock_date);
        let row_from = frappe.datetime.str_to_obj(row.from_date);

        if (row_from >= lock_dt) {
            frm.fields_dict.custom_ticket_allowance_detail
                .grid.grid_rows_by_docname[cdn]
                .toggle_editable("manual_paid", false);
        } else {
            frm.fields_dict.custom_ticket_allowance_detail
                .grid.grid_rows_by_docname[cdn]
                .toggle_editable("manual_paid", true);
        }
    }
});

function sort_ticket_allowance(frm) {
    if (!frm.doc.custom_ticket_allowance_detail) return;

    frm.doc.custom_ticket_allowance_detail.sort(function(a, b) {
        return new Date(a.from_date) - new Date(b.from_date);
    });

    frm.refresh_field("custom_ticket_allowance_detail");
}

frappe.ui.form.on("Ticket Allowance Detail", {
    form_render(frm, cdt, cdn) {
        setTimeout(() => {
            $('.grid-delete-row').hide();
            $('.grid-insert-row-below').hide();
            $('.grid-insert-row').hide();
        }, 100);

        let row = locals[cdt][cdn];
        if (!row.references_data) return;

        setTimeout(() => {
            let grid_row = frm.fields_dict
                .custom_ticket_allowance_detail
                .grid
                .grid_rows_by_docname[cdn];

            if (!grid_row || !grid_row.grid_form) return;

            let field = grid_row.grid_form.fields_dict.references;
            if (!field) return;

            field.$wrapper.html(row.references_data);
        }, 200);
    },

    amount(frm, cdt, cdn) {
        let row = locals[cdt][cdn];

        if (flt(row.amount) < flt(row.paid_amount)) {
            frappe.throw(__("Amount cannot be less than Paid Amount"));
        }

        row.outstanding_amount = Math.max(
            0,
            flt(row.amount) - flt(row.paid_amount)
        );

        refresh_field("custom_ticket_allowance_detail");
    }
});