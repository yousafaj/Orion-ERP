// frappe.ui.form.on("Job Offer", {
//     job_offer_term_template(frm) {

//         if (!frm.doc.job_offer_term_template) {
//             return;
//         }

//         frappe.call({
//             method: "frappe.client.get",
//             args: {
//                 doctype: "Job Offer Term Template",
//                 name: frm.doc.job_offer_term_template
//             },
//             callback: function(r) {

//                 if (r.message) {

//                     // clear existing rows only when template changes
//                     frm.clear_table("offer_terms");

//                     (r.message.offer_terms || []).forEach(term => {

//                         let row = frm.add_child("offer_terms");

//                         row.offer_term = term.offer_term;
//                         row.value = term.value;
//                     });

//                     frm.refresh_field("offer_terms");
//                 }
//             }
//         });
//     },

//     refresh: function(frm) {


//         custom_dob(frm) {
//                 if (!frm.doc.custom_dob) {
//                     frm.set_value("custom_age", 0);
//                     return;
//                 }

//                 const dob = frappe.datetime.str_to_obj(frm.doc.custom_dob);
//                 const today = new Date();

//                 if (dob > today) {
//                     frappe.msgprint(__("Date of Birth cannot be in the future."));
//                     frm.set_value("custom_dob", "");
//                     return;
//                 }

//                 let age = today.getFullYear() - dob.getFullYear();
//                 const m = today.getMonth() - dob.getMonth();
//                 if (m < 0 || (m === 0 && today.getDate() < dob.getDate())) {
//                     age--;
//                 }

//                 frm.set_value("custom_age", age);
//             },


//         const hide_for = [
//             "elizabeth@oriongroup.ae",
//             "jayshree@oriongroup.ae"
//         ];

//         // Hide only for these two users, and only after the record is saved
//         const hide = !frm.is_new() && hide_for.includes(frappe.session.user);

//         frm.set_df_property("offer_terms", "hidden", hide ? 1 : 0);
//         frm.set_df_property("custom_additional_allowance", "hidden", hide ? 1 : 0);


//     if (frm.doc.workflow_state === "Approved") {

//         frm.add_custom_button(__('Visa Processing'), function() {

//             frappe.model.with_doctype('Visa Processing', function() {

//                 // Create new Visa Processing document
//                 let doc = frappe.model.get_new_doc('Visa Processing');

//                 // Fetch Job Offer details
//                 doc.job_applicant = frm.doc.job_applicant;
//                 doc.candidate_name = frm.doc.applicant_name;

//                 // Fields that must not be copied from a child row
//                 const skip_fields = [
//                     'name', 'parent', 'parentfield', 'parenttype',
//                     'doctype', 'idx', 'owner', 'creation',
//                     'modified', 'modified_by', 'docstatus'
//                 ];

//                 // Helper: copy all rows from a source table to a target table
//                 function copy_table(source_rows, target_fieldname) {
//                     (source_rows || []).forEach(source_row => {
//                         let child = frappe.model.add_child(doc, target_fieldname);

//                         Object.keys(source_row).forEach(field => {
//                             if (!skip_fields.includes(field)) {
//                                 child[field] = source_row[field];
//                             }
//                         });
//                     });
//                 }

//                 // Copy Certificates table
//                 copy_table(frm.doc.custom_certificates, 'certificates');

//                 // Copy Job Offer Terms table
//                 // Job Offer: offer_terms  ->  Visa Processing: job_offer_terms
//                 copy_table(frm.doc.offer_terms, 'job_offer_terms');

//                 // Open new Visa Processing document
//                 frappe.set_route('Form', 'Visa Processing', doc.name);

//             });

//         }, __('Actions'));
//     }
// }




// });

function toggle_rejection_reason(frm) {
    const show =
        frm.doc.workflow_state === "Rejected" || !!frm.doc.custom_rejection_reason;
    frm.toggle_display("custom_rejection_reason", show);
}


function sync_passport_row(frm) {
    const rows = frm.doc.custom_certificates || [];
    let row = rows.find(r => r.certification_name === "Passport");

    // Both fields empty: remove the auto-added row
    if (!frm.doc.custom_passport_no && !frm.doc.custom_passport_exp) {
        if (row) {
            frm.get_field("custom_certificates")
                .grid.grid_rows_by_docname[row.name]?.remove();
        }
        return;
    }

    if (!row) {
        row = frm.add_child("custom_certificates", {
            certification_name: "Passport",
        });
    }

    row.reference_no = frm.doc.custom_passport_no;
    row.date_of_expiry = frm.doc.custom_passport_exp;
    frm.refresh_field("custom_certificates");
}




frappe.ui.form.on("Job Offer", {
    job_offer_term_template(frm) {
        if (!frm.doc.job_offer_term_template) {
            return;
        }

        frappe.call({
            method: "frappe.client.get",
            args: {
                doctype: "Job Offer Term Template",
                name: frm.doc.job_offer_term_template
            },
            callback: function (r) {
                if (r.message) {
                    // clear existing rows only when template changes
                    frm.clear_table("offer_terms");

                    (r.message.offer_terms || []).forEach(term => {
                        let row = frm.add_child("offer_terms");
                        row.offer_term = term.offer_term;
                        row.value = term.value;
                    });

                    frm.refresh_field("offer_terms");
                }
            }
        });
    },

    custom_dob(frm) {
        if (!frm.doc.custom_dob) {
            frm.set_value("custom_age", 0);
            return;
        }

        const dob = frappe.datetime.str_to_obj(frm.doc.custom_dob);
        const today = new Date();

        if (dob > today) {
            frappe.msgprint(__("Date of Birth cannot be in the future."));
            frm.set_value("custom_dob", "");
            return;
        }

        let age = today.getFullYear() - dob.getFullYear();
        const m = today.getMonth() - dob.getMonth();
        if (m < 0 || (m === 0 && today.getDate() < dob.getDate())) {
            age--;
        }

        frm.set_value("custom_age", age);
    },

    custom_passport_no(frm) {
    sync_passport_row(frm);
    },

    custom_passport_exp(frm) {
        sync_passport_row(frm);
    },



    refresh: function (frm) {

        toggle_rejection_reason(frm);

        const hide_for = [
            "elizabeth@oriongroup.ae",
            "jayshree@oriongroup.ae"
        ];

        // Hide only for these two users, and only after the record is saved
        const hide = !frm.is_new() && hide_for.includes(frappe.session.user);

        frm.set_df_property("offer_terms", "hidden", hide ? 1 : 0);
        frm.set_df_property("custom_additional_allowance", "hidden", hide ? 1 : 0);

        if (frm.doc.workflow_state === "Approved") {
            frm.add_custom_button(__("Visa Processing"), function () {
                frappe.model.with_doctype("Visa Processing", function () {
                    // Create new Visa Processing document
                    let doc = frappe.model.get_new_doc("Visa Processing");

                    // Fetch Job Offer details
                    doc.job_applicant = frm.doc.job_applicant;
                    doc.candidate_name = frm.doc.applicant_name;

                    // Fields that must not be copied from a child row
                    const skip_fields = [
                        "name", "parent", "parentfield", "parenttype",
                        "doctype", "idx", "owner", "creation",
                        "modified", "modified_by", "docstatus"
                    ];

                    // Helper: copy all rows from a source table to a target table
                    function copy_table(source_rows, target_fieldname) {
                        (source_rows || []).forEach(source_row => {
                            let child = frappe.model.add_child(doc, target_fieldname);

                            Object.keys(source_row).forEach(field => {
                                if (!skip_fields.includes(field)) {
                                    child[field] = source_row[field];
                                }
                            });
                        });
                    }

                    // Job Offer: custom_certificates -> Visa Processing: certificates
                    copy_table(frm.doc.custom_certificates, "certificates");

                    // Job Offer: offer_terms -> Visa Processing: job_offer_terms
                    copy_table(frm.doc.offer_terms, "job_offer_terms");

                    // Open new Visa Processing document
                    frappe.set_route("Form", "Visa Processing", doc.name);
                });
            }, __("Actions"));
        }
    },


        before_workflow_action(frm) {
        // change "Reject" to your exact workflow action name
        if (frm.selected_workflow_action !== "Reject") {
            return;
        }

        // Reason already filled: let the action go through
        if (frm.doc.custom_rejection_reason) {
            return;
        }

        // Reveal the field and make it mandatory
        frm.toggle_display("custom_rejection_reason", true);
        frm.set_df_property("custom_rejection_reason", "reqd", 1);
        frm.scroll_to_field("custom_rejection_reason");

        frappe.msgprint(
            __("Please enter the Rejection Reason before rejecting this Job Offer.")
        );

        // Release the frozen screen, then stop the workflow action
        frappe.dom.unfreeze();
        setTimeout(() => frappe.dom.unfreeze(), 300);

        return Promise.reject();
    },



    job_applicant(frm) {
        if (!frm.doc.job_applicant) {
            return;
        }

        frappe.call({
            method: "orion_erp.orion_erp.validations.job_offer_hooks.get_interview_details",
            args: { job_applicant: frm.doc.job_applicant },
            callback(r) {
                const data = r.message || {};
                Object.keys(data).forEach(field => {
                    frm.set_value(field, data[field]);
                });
            },
        });
    },

});