// frappe.ui.form.on("Visa Processing", {
// 	refresh: function(frm) {


//         const hide_for = [
//             "elizabeth@oriongroup.ae",
//             "jayshree@oriongroup.ae"
//         ];

//         // Hide only for these two users, and only after the record is saved
//         const hide = !frm.is_new() && hide_for.includes(frappe.session.user);

//         frm.set_df_property("job_offer_terms", "hidden", hide ? 1 : 0);
//         frm.set_df_property("custom_additional_allowance", "hidden", hide ? 1 : 0);



//         if (frm.doc.change_status_approval === "Approved" && frm.doc.staff_category === "Non Office Staff" && !frm.is_new()) {

//             frm.add_custom_button(__('Send to Operations'), function() {
//                 frappe.confirm(__('Send the details and driving license copy to the Operations department?'), function() {
//                     frappe.call({
//                         method: 'orion_erp.orion_erp.doctype.visa_processing.visa_processing.send_to_operations',
//                         args: { docname: frm.doc.name },
//                         freeze: true,
//                         freeze_message: __('Sending...'),
//                         callback: function(r) {
//                             if (r.message === 'sent') {
//                                 frappe.show_alert({message: __('Sent to Operations'), indicator: 'green'});
//                                 frm.reload_doc();
//                             }
//                         }
//                     });
//                 });
//             }, __('Actions'));
//         }

        

//         // Show button only when status is Approved
//         // if (frm.doc.status === "Approved" && !frm.is_new()) {

//         if (
//             frm.doc.status === "Approved" ||
//             frm.doc.change_status_approval === "Approved" &&
//             !frm.is_new()
//         ) {


//             frm.add_custom_button(__('Create Employee'), function() {

//                 frappe.model.with_doctype('Employee', function() {

//                     // Create new Employee document
//                     let employee = frappe.model.get_new_doc('Employee');

//                     // Fetch candidate name
//                     employee.first_name = frm.doc.candidate_name;
//                     employee.custom_source_of_the_hiring = frm.doc.job_applicant

//                     // Fields that must not be copied from a child row
//                     const skip_fields = [
//                         'name',
//                         'parent',
//                         'parentfield',
//                         'parenttype',
//                         'doctype',
//                         'idx',
//                         'owner',
//                         'creation',
//                         'modified',
//                         'modified_by',
//                         'docstatus'
//                     ];

//                     // Copy Certificates child table
//                     (frm.doc.certificates || []).forEach(source_row => {

//                         let child = frappe.model.add_child(
//                             employee,
//                             'Employee cdt',
//                             'custom_certificates'
//                         );

//                         // Copy all certificate fields
//                         Object.keys(source_row).forEach(field => {

//                             if (!skip_fields.includes(field)) {
//                                 child[field] = source_row[field];
//                             }
//                         });

//                     });

//                     // Copy Job Offer Terms child table
//                     // Visa Processing: custom_job_offer_terms -> Employee: custom_job_offer_terms
//                     (frm.doc.custom_job_offer_terms || frm.doc.job_offer_terms || []).forEach(source_row => {

//                         let child = frappe.model.add_child(
//                             employee,
//                             'Job Offer Term',
//                             'custom_job_offer_terms'
//                         );

//                         Object.keys(source_row).forEach(field => {

//                             if (!skip_fields.includes(field)) {
//                                 child[field] = source_row[field];
//                             }
//                         });

//                     });

//                     // Open Employee form
//                     frappe.set_route(
//                         'Form',
//                         'Employee',
//                         employee.name
//                     );

//                 });

//             }, __('Actions'));

//         }
//     }

// });


// Fields that must not be copied from a child row
const SKIP_FIELDS = [
    'name', 'parent', 'parentfield', 'parenttype', 'doctype',
    'idx', 'owner', 'creation', 'modified', 'modified_by', 'docstatus'
];

// ---- Fetch Additional Allowance from the Job Offer ----
// Job Offer.custom_additional_allowance -> Visa Processing.custom_additional_allowance
// (both tables use the same child doctype: Additional Allowances)
async function fetch_additional_allowance(frm, overwrite) {
    if (!frm.doc.job_applicant || frm.fetching_allowance) return;
    frm.fetching_allowance = true;

    try {
        const offers = await frappe.db.get_list('Job Offer', {
            filters: { job_applicant: frm.doc.job_applicant, docstatus: ['!=', 2] },
            fields: ['name'],
            order_by: 'docstatus desc, creation desc',
            limit: 1
        });

        if (!offers.length) {
            frappe.show_alert({
                message: __('No Job Offer found for applicant {0}', [frm.doc.job_applicant]),
                indicator: 'orange'
            }, 7);
            return;
        }

        const offer = await frappe.db.get_doc('Job Offer', offers[0].name);
        const rows = offer.custom_additional_allowance || [];
        if (!rows.length) return;

        // Do not replace rows the user already has unless asked to
        if (!overwrite && (frm.doc.custom_additional_allowance || []).length) return;

        frm.clear_table('custom_additional_allowance');
        rows.forEach(source_row => {
            const child = frm.add_child('custom_additional_allowance');
            Object.keys(source_row).forEach(field => {
                if (!SKIP_FIELDS.includes(field)) {
                    child[field] = source_row[field];
                }
            });
        });
        frm.refresh_field('custom_additional_allowance');
        frm.dirty();
    } finally {
        frm.fetching_allowance = false;
    }
}

frappe.ui.form.on("Visa Processing", {
    // Applicant picked or changed -> pull the allowance table from the Job Offer
    job_applicant: function(frm) {
        fetch_additional_allowance(frm, true);
    },

	refresh: function(frm) {

        // New Visa Processing opened with the applicant already set
        if (frm.is_new() && frm.doc.job_applicant
                && !(frm.doc.custom_additional_allowance || []).length) {
            fetch_additional_allowance(frm, false);
        }

        // Manual refresh from the Job Offer
        if (!frm.is_new()) {
            frm.add_custom_button(__('Fetch Additional Allowance'), function() {
                if ((frm.doc.custom_additional_allowance || []).length) {
                    frappe.confirm(
                        __('Replace the existing Additional Allowance rows with the ones from the Job Offer?'),
                        () => fetch_additional_allowance(frm, true)
                    );
                } else {
                    fetch_additional_allowance(frm, true);
                }
            }, __('Actions'));
        }

        const hide_for = [
            "elizabeth@oriongroup.ae",
            "jayshree@oriongroup.ae"
        ];

        // Hide only for these two users, and only after the record is saved
        const hide = !frm.is_new() && hide_for.includes(frappe.session.user);

        frm.set_df_property("job_offer_terms", "hidden", hide ? 1 : 0);
        frm.set_df_property("custom_additional_allowance", "hidden", hide ? 1 : 0);



        if (frm.doc.change_status_approval === "Approved" && frm.doc.staff_category === "Non Office Staff" && !frm.is_new()) {

            frm.add_custom_button(__('Send to Operations'), function() {
                frappe.confirm(__('Send the details and driving license copy to the Operations department?'), function() {
                    frappe.call({
                        method: 'orion_erp.orion_erp.doctype.visa_processing.visa_processing.send_to_operations',
                        args: { docname: frm.doc.name },
                        freeze: true,
                        freeze_message: __('Sending...'),
                        callback: function(r) {
                            if (r.message === 'sent') {
                                frappe.show_alert({message: __('Sent to Operations'), indicator: 'green'});
                                frm.reload_doc();
                            }
                        }
                    });
                });
            }, __('Actions'));
        }

        

        // Show button only when status is Approved
        // if (frm.doc.status === "Approved" && !frm.is_new()) {

        if (
            frm.doc.status === "Approved" ||
            frm.doc.change_status_approval === "Approved" &&
            !frm.is_new()
        ) {


            frm.add_custom_button(__('Create Employee'), function() {

                frappe.model.with_doctype('Employee', function() {

                    // Create new Employee document
                    let employee = frappe.model.get_new_doc('Employee');

                    // Fetch candidate name
                    employee.first_name = frm.doc.candidate_name;
                    employee.custom_source_of_the_hiring = frm.doc.job_applicant;

                    // Copy Certificates child table
                    (frm.doc.certificates || []).forEach(source_row => {

                        let child = frappe.model.add_child(
                            employee,
                            'Employee cdt',
                            'custom_certificates'
                        );

                        // Copy all certificate fields
                        Object.keys(source_row).forEach(field => {

                            if (!SKIP_FIELDS.includes(field)) {
                                child[field] = source_row[field];
                            }
                        });

                    });

                    // Copy Job Offer Terms child table
                    // Visa Processing: custom_job_offer_terms -> Employee: custom_job_offer_terms
                    (frm.doc.custom_job_offer_terms || frm.doc.job_offer_terms || []).forEach(source_row => {

                        let child = frappe.model.add_child(
                            employee,
                            'Job Offer Term',
                            'custom_job_offer_terms'
                        );

                        Object.keys(source_row).forEach(field => {

                            if (!SKIP_FIELDS.includes(field)) {
                                child[field] = source_row[field];
                            }
                        });

                    });

                    // Open Employee form
                    frappe.set_route(
                        'Form',
                        'Employee',
                        employee.name
                    );

                });

            }, __('Actions'));

        }
    },



        // Recalculate whenever the form loads, a row is added or removed, and just before saving
    expense_table_add(frm) {
        calculate_total_expense(frm);
    },
    expense_table_remove(frm) {
        calculate_total_expense(frm);
    },
    validate(frm) {
        calculate_total_expense(frm);
    },
});

// IMPORTANT: this name must be exactly the child doctype of the Expense Table field
frappe.ui.form.on("Visa Expense", {
    amount(frm) {
        calculate_total_expense(frm);
    },
    expense_table_remove(frm) {
        calculate_total_expense(frm);
    },
});

function calculate_total_expense(frm) {
    let total = 0;
    (frm.doc.expense_table || []).forEach((row) => {
        total += flt(row.amount);
    });
    if (flt(frm.doc.total_expense) !== total) {
        frm.set_value("total_expense", total);
    }
}

//     expense_table_remove(frm) {
//         calculate_total_expense(frm);
//     },


// });


// frappe.ui.form.on("Visa Expense", {
//     amount(frm) {
//         calculate_total_expense(frm);
//     },
// });

// function calculate_total_expense(frm) {
//     let total = 0;
//     (frm.doc.expense_table || []).forEach((row) => {
//         total += flt(row.amount);
//     });
//     if (flt(frm.doc.total_expense) !== total) {
//         frm.set_value("total_expense", total);
//     }
// }