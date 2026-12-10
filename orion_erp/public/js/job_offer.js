// // frappe.ui.form.on("Job Offer", {
// //     job_offer_term_template(frm) {

// //         if (!frm.doc.job_offer_term_template) {
// //             return;
// //         }

// //         frappe.call({
// //             method: "frappe.client.get",
// //             args: {
// //                 doctype: "Job Offer Term Template",
// //                 name: frm.doc.job_offer_term_template
// //             },
// //             callback: function(r) {

// //                 if (r.message) {

// //                     // clear existing rows only when template changes
// //                     frm.clear_table("offer_terms");

// //                     (r.message.offer_terms || []).forEach(term => {

// //                         let row = frm.add_child("offer_terms");

// //                         row.offer_term = term.offer_term;
// //                         row.value = term.value;
// //                     });

// //                     frm.refresh_field("offer_terms");
// //                 }
// //             }
// //         });
// //     },

// //     refresh: function(frm) {


// //         custom_dob(frm) {
// //                 if (!frm.doc.custom_dob) {
// //                     frm.set_value("custom_age", 0);
// //                     return;
// //                 }

// //                 const dob = frappe.datetime.str_to_obj(frm.doc.custom_dob);
// //                 const today = new Date();

// //                 if (dob > today) {
// //                     frappe.msgprint(__("Date of Birth cannot be in the future."));
// //                     frm.set_value("custom_dob", "");
// //                     return;
// //                 }

// //                 let age = today.getFullYear() - dob.getFullYear();
// //                 const m = today.getMonth() - dob.getMonth();
// //                 if (m < 0 || (m === 0 && today.getDate() < dob.getDate())) {
// //                     age--;
// //                 }

// //                 frm.set_value("custom_age", age);
// //             },


// //         const hide_for = [
// //             "elizabeth@oriongroup.ae",
// //             "jayshree@oriongroup.ae"
// //         ];

// //         // Hide only for these two users, and only after the record is saved
// //         const hide = !frm.is_new() && hide_for.includes(frappe.session.user);

// //         frm.set_df_property("offer_terms", "hidden", hide ? 1 : 0);
// //         frm.set_df_property("custom_additional_allowance", "hidden", hide ? 1 : 0);


// //     if (frm.doc.workflow_state === "Approved") {

// //         frm.add_custom_button(__('Visa Processing'), function() {

// //             frappe.model.with_doctype('Visa Processing', function() {

// //                 // Create new Visa Processing document
// //                 let doc = frappe.model.get_new_doc('Visa Processing');

// //                 // Fetch Job Offer details
// //                 doc.job_applicant = frm.doc.job_applicant;
// //                 doc.candidate_name = frm.doc.applicant_name;

// //                 // Fields that must not be copied from a child row
// //                 const skip_fields = [
// //                     'name', 'parent', 'parentfield', 'parenttype',
// //                     'doctype', 'idx', 'owner', 'creation',
// //                     'modified', 'modified_by', 'docstatus'
// //                 ];

// //                 // Helper: copy all rows from a source table to a target table
// //                 function copy_table(source_rows, target_fieldname) {
// //                     (source_rows || []).forEach(source_row => {
// //                         let child = frappe.model.add_child(doc, target_fieldname);

// //                         Object.keys(source_row).forEach(field => {
// //                             if (!skip_fields.includes(field)) {
// //                                 child[field] = source_row[field];
// //                             }
// //                         });
// //                     });
// //                 }

// //                 // Copy Certificates table
// //                 copy_table(frm.doc.custom_certificates, 'certificates');

// //                 // Copy Job Offer Terms table
// //                 // Job Offer: offer_terms  ->  Visa Processing: job_offer_terms
// //                 copy_table(frm.doc.offer_terms, 'job_offer_terms');

// //                 // Open new Visa Processing document
// //                 frappe.set_route('Form', 'Visa Processing', doc.name);

// //             });

// //         }, __('Actions'));
// //     }
// // }




// // });




// function show_attachment_popup(row) {
//     const url = row.attachment;
//     const name = decodeURIComponent(url).toLowerCase();
//     const types = {
//         png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", gif: "image/gif",
//         webp: "image/webp", bmp: "image/bmp", svg: "image/svg+xml", pdf: "application/pdf",
//     };
//     const ext = (name.match(/\.(png|jpe?g|gif|webp|bmp|svg|pdf)(&|\?|$)/) || [])[1];
//     const mime = types[ext];

//     const d = new frappe.ui.Dialog({
//         title: row.certification_name || __("Attachment"),
//         size: "extra-large",
//         fields: [{ fieldtype: "HTML", fieldname: "preview" }],
//         primary_action_label: __("Download"),
//         primary_action() { window.open(url); },
//     });
//     d.$wrapper.css("z-index", 3000);
//     d.show();
//     d.$wrapper.next(".modal-backdrop").css("z-index", 2990);
//     const box = d.fields_dict.preview.$wrapper;

//     if (!mime) {
//         box.html(`<div class="text-muted">${__("This file type cannot be previewed. Use Download.")}</div>`);
//         return;
//     }

//     if (mime.startsWith("image/")) {
//         box.html(`<div style="text-align:center;"><img src="${url}" style="max-width:100%;max-height:75vh;"></div>`);
//     } else {
//         box.html(`<iframe src="${url}" style="width:100%;height:75vh;border:0;"></iframe>`);
//     }
// }



// function toggle_rejection_reason(frm) {
//     const show =
//         frm.doc.workflow_state === "Rejected" || !!frm.doc.custom_rejection_reason;
//     frm.toggle_display("custom_rejection_reason", show);
// }


// function sync_passport_row(frm) {
//     const rows = frm.doc.custom_certificates || [];
//     let row = rows.find(r => r.certification_name === "Passport");

//     // Both fields empty: remove the auto-added row
//     if (!frm.doc.custom_passport_no && !frm.doc.custom_passport_exp) {
//         if (row) {
//             frm.get_field("custom_certificates")
//                 .grid.grid_rows_by_docname[row.name]?.remove();
//         }
//         return;
//     }

//     if (!row) {
//         row = frm.add_child("custom_certificates", {
//             certification_name: "Passport",
//         });
//     }

//     row.reference_no = frm.doc.custom_passport_no;
//     row.date_of_expiry = frm.doc.custom_passport_exp;
//     frm.refresh_field("custom_certificates");
// }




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
//             callback: function (r) {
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

//     custom_dob(frm) {
//         if (!frm.doc.custom_dob) {
//             frm.set_value("custom_age", 0);
//             return;
//         }

//         const dob = frappe.datetime.str_to_obj(frm.doc.custom_dob);
//         const today = new Date();

//         if (dob > today) {
//             frappe.msgprint(__("Date of Birth cannot be in the future."));
//             frm.set_value("custom_dob", "");
//             return;
//         }

//         let age = today.getFullYear() - dob.getFullYear();
//         const m = today.getMonth() - dob.getMonth();
//         if (m < 0 || (m === 0 && today.getDate() < dob.getDate())) {
//             age--;
//         }

//         frm.set_value("custom_age", age);
//     },

//     custom_passport_no(frm) {
//     sync_passport_row(frm);
//     },

//     custom_passport_exp(frm) {
//         sync_passport_row(frm);
//     },



//     refresh: function (frm) {



//         const btn = frappe.meta.get_docfields("Employee cdt").find(f => f.fieldtype === "Button");
// if (btn && frm.fields_dict.custom_certificates) {
//     frm.fields_dict.custom_certificates.grid.wrapper
//         .off("click.viewatt")
//         .on("click.viewatt", `[data-fieldname="${btn.fieldname}"]`, function () {
//             const docname = $(this).closest(".grid-row").attr("data-name");
//             const row = locals["Employee cdt"][docname];
//             if (!row || !row.attachment) {
//                 frappe.msgprint(__("There is no attachment in this row."));
//                 return;
//             }
//             frappe.ui.form.handlers["Employee cdt"]
//                 && console.log("viewatt clicked", row.attachment);
//             show_attachment_popup(row);
//         });
// }

//         toggle_rejection_reason(frm);

//         const hide_for = [
//             "elizabeth@oriongroup.ae",
//             "jayshree@oriongroup.ae"
//         ];

//         // Hide only for these two users, and only after the record is saved
//         const hide = !frm.is_new() && hide_for.includes(frappe.session.user);

//         frm.set_df_property("offer_terms", "hidden", hide ? 1 : 0);
//         frm.set_df_property("custom_additional_allowance", "hidden", hide ? 1 : 0);

//         if (frm.doc.workflow_state === "Approved") {
//             frm.add_custom_button(__("Visa Processing"), function () {
//                 frappe.model.with_doctype("Visa Processing", function () {
//                     // Create new Visa Processing document
//                     let doc = frappe.model.get_new_doc("Visa Processing");

//                     // Fetch Job Offer details
//                     doc.job_applicant = frm.doc.job_applicant;
//                     doc.candidate_name = frm.doc.applicant_name;

//                     // Fields that must not be copied from a child row
//                     const skip_fields = [
//                         "name", "parent", "parentfield", "parenttype",
//                         "doctype", "idx", "owner", "creation",
//                         "modified", "modified_by", "docstatus"
//                     ];

//                     // Helper: copy all rows from a source table to a target table
//                     function copy_table(source_rows, target_fieldname) {
//                         (source_rows || []).forEach(source_row => {
//                             let child = frappe.model.add_child(doc, target_fieldname);

//                             Object.keys(source_row).forEach(field => {
//                                 if (!skip_fields.includes(field)) {
//                                     child[field] = source_row[field];
//                                 }
//                             });
//                         });
//                     }

//                     // Job Offer: custom_certificates -> Visa Processing: certificates
//                     copy_table(frm.doc.custom_certificates, "certificates");

//                     // Job Offer: offer_terms -> Visa Processing: job_offer_terms
//                     copy_table(frm.doc.offer_terms, "job_offer_terms");

//                     // Open new Visa Processing document
//                     frappe.set_route("Form", "Visa Processing", doc.name);
//                 });
//             }, __("Actions"));
//         }
//     },


//         before_workflow_action(frm) {
//         // change "Reject" to your exact workflow action name
//         if (frm.selected_workflow_action !== "Reject") {
//             return;
//         }

//         // Reason already filled: let the action go through
//         if (frm.doc.custom_rejection_reason) {
//             return;
//         }

//         // Reveal the field and make it mandatory
//         frm.toggle_display("custom_rejection_reason", true);
//         frm.set_df_property("custom_rejection_reason", "reqd", 1);
//         frm.scroll_to_field("custom_rejection_reason");

//         frappe.msgprint(
//             __("Please enter the Rejection Reason before rejecting this Job Offer.")
//         );

//         // Release the frozen screen, then stop the workflow action
//         frappe.dom.unfreeze();
//         setTimeout(() => frappe.dom.unfreeze(), 300);

//         return Promise.reject();
//     },



//     job_applicant(frm) {
//         if (!frm.doc.job_applicant) {
//             return;
//         }

//         frappe.call({
//             method: "orion_erp.orion_erp.validations.job_offer_hooks.get_interview_details",
//             args: { job_applicant: frm.doc.job_applicant },
//             callback(r) {
//                 const data = r.message || {};
//                 Object.keys(data).forEach(field => {
//                     frm.set_value(field, data[field]);
//                 });
//             },
//         });
//     },



        

// });



// frappe.ui.form.on("Employee cdt", {
//     view_attachment(frm, cdt, cdn) {
//         console.log("view_attachment clicked");   // remove after testing
//         const row = locals[cdt][cdn];
//         const url = row.attachment;

//         if (!url) {
//             frappe.msgprint(__("There is no attachment in this row."));
//             return;
//         }

//         const name = decodeURIComponent(url).toLowerCase();
//         const types = {
//             png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg",
//             gif: "image/gif", webp: "image/webp", bmp: "image/bmp",
//             svg: "image/svg+xml", pdf: "application/pdf",
//         };
//         const ext = (name.match(/\.(png|jpe?g|gif|webp|bmp|svg|pdf)(&|\?|$)/) || [])[1];
//         const mime = types[ext];

//         const d = new frappe.ui.Dialog({
//             title: row.certification_name || __("Attachment"),
//             size: "extra-large",
//             fields: [{ fieldtype: "HTML", fieldname: "preview" }],
//             primary_action_label: __("Download"),
//             primary_action() { window.open(url); },
//         });
//         d.$wrapper.css("z-index", 3000);
//         d.fields_dict.preview.$wrapper.html(`<div class="text-muted">${__("Loading...")}</div>`);
//         d.show();
//         d.$wrapper.next(".modal-backdrop").css("z-index", 2990);

//         if (!mime) {
//             d.fields_dict.preview.$wrapper.html(
//                 `<div class="text-muted">${__("This file type cannot be previewed. Use Download.")}</div>`
//             );
//             return;
//         }

//         fetch(url, { credentials: "same-origin" })
//             .then(r => r.blob())
//             .then(blob => {
//                 const obj = URL.createObjectURL(new Blob([blob], { type: mime }));
//                 d.fields_dict.preview.$wrapper.html(
//                     mime.startsWith("image/")
//                         ? `<div style="text-align:center;"><img src="${obj}" style="max-width:100%;max-height:75vh;"></div>`
//                         : `<iframe src="${obj}" style="width:100%;height:75vh;border:0;"></iframe>`
//                 );
//             })
//             .catch(() => {
//                 d.fields_dict.preview.$wrapper.html(
//                     `<div class="text-danger">${__("Could not load the file.")}</div>`
//                 );
//             });
//     },
// });




// ---------------------------------------------------------------
// Attachment preview popup (image / pdf) for the Certificates table
// ---------------------------------------------------------------
function show_attachment_popup(row) {
    // Stop a fast double click from opening two dialogs
    if (window._att_dialog_open) return;
    window._att_dialog_open = true;

    const url = row.attachment;
    const name = decodeURIComponent(url).toLowerCase();
    const types = {
        png: "image/png", jpg: "image/jpeg", jpeg: "image/jpeg", gif: "image/gif",
        webp: "image/webp", bmp: "image/bmp", svg: "image/svg+xml", pdf: "application/pdf",
    };
    const ext = (name.match(/\.(png|jpe?g|gif|webp|bmp|svg|pdf)(&|\?|$)/) || [])[1];
    const mime = types[ext];

    const d = new frappe.ui.Dialog({
        title: row.certification_name || __("Attachment"),
        size: "extra-large",
        fields: [{ fieldtype: "HTML", fieldname: "preview" }],
        primary_action_label: __("Download"),
        primary_action() { window.open(url); },
    });
    d.onhide = () => { window._att_dialog_open = false; };
    d.$wrapper.css("z-index", 3000);
    d.show();
    d.$wrapper.next(".modal-backdrop").css("z-index", 2990);
    const box = d.fields_dict.preview.$wrapper;

    if (!mime) {
        box.html(`<div class="text-muted">${__("This file type cannot be previewed. Use Download.")}</div>`);
        return;
    }

    // No fetch(): img / iframe are not blocked by CORS
    if (mime.startsWith("image/")) {
        box.html(`<div style="text-align:center;"><img src="${url}" style="max-width:100%;max-height:75vh;"></div>`);
    } else {
        box.html(`<iframe src="${url}" style="width:100%;height:75vh;border:0;"></iframe>`);
    }
}

// ---------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------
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

// Bind the "View Attachment" button click ONCE (on document, namespaced).
// .off() first means only one copy ever exists, however often refresh runs.
function bind_view_attachment_click() {
    const btn = frappe.meta
        .get_docfields("Employee cdt")
        .find(f => f.fieldtype === "Button");
    if (!btn) return;

    $(document)
        .off("click.viewatt")
        .on("click.viewatt", `.grid-row [data-fieldname="${btn.fieldname}"]`, function (e) {
            // Only act on the Job Offer form
            if (!window.cur_frm || cur_frm.doctype !== "Job Offer") return;

            e.stopImmediatePropagation();

            const docname = $(this).closest(".grid-row").attr("data-name");
            const row = locals["Employee cdt"] && locals["Employee cdt"][docname];

            if (!row || !row.attachment) {
                frappe.msgprint(__("There is no attachment in this row."));
                return;
            }
            show_attachment_popup(row);
        });
}

// ---------------------------------------------------------------
// Job Offer form
// ---------------------------------------------------------------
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

    refresh(frm) {
        bind_view_attachment_click();

        toggle_rejection_reason(frm);

        const hide_for = [
            "elizabeth@oriongroup.ae",
            "jayshree@oriongroup.ae"
        ];

        // Hide only for these two users, and only after the record is saved
        const approval_started = !!frm.doc.workflow_state && frm.doc.workflow_state !== "Draft";

        const hide = !frm.is_new()
            && approval_started
            && hide_for.includes((frappe.session.user || "").toLowerCase());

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