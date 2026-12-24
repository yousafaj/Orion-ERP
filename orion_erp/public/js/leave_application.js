const APPROVAL_FLOW = [

    {
        approver_field: "leave_approver",
        status_field: "custom_initial_approver_status"
    },

    {
        approver_field: "custom_leave_approver_1",
        status_field: "custom_status_approver1"
    },

    {
        approver_field: "custom_leave_approver_2",
        status_field: "custom_status_approver2"
    },

    {
        approver_field: "custom_leave_approver_4",
        status_field: "custom_status_approver4"
    },

    {
        approver_field: "custom_leave_approver_5",
        status_field: "custom_status_approver5"
    }
];

const HR_MANAGEMENT_OFFICE_DEPARTMENTS = new Set(
    ["Human Resources", "Management"].flatMap(department =>
        ["OEST", "OIFM", "OBR"].map(company => `${department} - ${company}`)
    )
);

function get_approval_flow(doc) {
    if (doc.custom_employee_category === "Non-Office") return APPROVAL_FLOW.slice(0, 4);
    if (doc.custom_employee_category === "Office") {
        if (HR_MANAGEMENT_OFFICE_DEPARTMENTS.has(doc.department)) {
            return [APPROVAL_FLOW[0], APPROVAL_FLOW[2]];
        }
        return APPROVAL_FLOW.slice(0, 3);
    }
    return APPROVAL_FLOW;
}


let _cached_override_roles = null;
let _cached_override_check = null;

function is_leave_override_user(frm) {
    if (_cached_override_check !== null) {
        return _cached_override_check;
    }
    frappe.call({
        method: "orion_erp.orion_erp.validations.leave_application.get_override_roles",
        async: false,
        callback: function(r) {
            if (r.message) {
                _cached_override_roles = r.message;
                _cached_override_check = frappe.user_roles.some(
                    role => r.message.includes(role)
                );
            } else {
                _cached_override_check = false;
            }
        }
    });
    return _cached_override_check;
}



frappe.ui.form.on("Leave Application", {
    leave_type(frm) {
        if (!frm.doc.leave_type) {
            $(".medical-cert-flag").remove();
            return;
        }

        frappe.call({
            method: "frappe.client.get_value",
            args: {
                doctype: "Leave Type",
                filters: {
                    name: frm.doc.leave_type
                },
                fieldname: [
                    "custom_medical_certificate_required",
                    "custom_medical_certificate_required_by"
                ]
            },
            callback: function (r) {
                if (!r.message) return;

                let required =
                    r.message.custom_medical_certificate_required;

                let hrs =
                    r.message.custom_medical_certificate_required_by;

                // Create a minimal draft server-side (bypasses mandatory checks)
                // so the doc has a real name before the user uploads a certificate
                if (required && frm.is_new() && frm.doc.employee) {
                    frappe.call({
                        method: "orion_erp.orion_erp.validations.leave_application.create_leave_application_draft",
                        args: {
                            employee: frm.doc.employee,
                            leave_type: frm.doc.leave_type,
                            company: frm.doc.company,
                            employee_name: frm.doc.employee_name
                        },
                        callback: function(r) {
                            if (r.message) {
                                let real_name = r.message;
                                let old_name = frm.doc.name;

                                // Move local data to the real name key
                                locals[frm.doctype][real_name] = frm.doc;
                                delete locals[frm.doctype][old_name];

                                frm.doc.name = real_name;
                                frm.docname = real_name;
                                delete frm.doc.__islocal;
                            }
                        }
                    });
                }

                update_medical_certificate_badge(
                    frm,
                    required,
                    hrs
                );


            }
        });
    },

    custom_medical_certificate(frm) {
        handle_medical_certificate_flag(frm);
    },
    employee(frm) {

        if (!frm.doc.employee) {
            return;
        }

        frappe.call({

            method:
            "orion_erp.orion_erp.validations.leave_application.get_employee_details",

            args: {
                employee: frm.doc.employee
            },

            callback: function(r) {

                if (!r.message) {
                    return;
                }

                let data = r.message;

                // EMPLOYEE DETAILS

                frm.set_value(
                    "employee_name",
                    data.employee_name || ""
                );

                frm.set_value(
                    "company",
                    data.company || ""
                );

                frm.set_value(
                    "department",
                    data.department || ""
                );

                frm.set_value(
                    "custom_employee_user_id",
                    data.user_id || ""
                );



                frm.set_value(
                    "custom_leave_approver_1",
                    data.custom_leave_approver_1 || ""
                );

                frm.set_value(
                    "custom_leave_approver_2",
                    data.custom_leave_approver_2 || ""
                );

                frm.set_value(
                    "custom_leave_approver_4",
                    data.custom_leave_approver_3 || ""
                );

                frm.set_value(
                    "custom_leave_approver_5",
                    data.custom_leave_approver_4 || ""
                );

                frm.refresh_fields();
            }
        });

        frm.set_query("leave_type", function() {
            return {
                query: "orion_erp.orion_erp.validations.leave_application.get_leave_types_for_employee",
                filters: { employee: frm.doc.employee, from_date: frm.doc.from_date }
            };
        });
    },
    before_submit(frm) {

        validate_all_approvals(frm);
    },
    leave_balance(frm) {
        set_leave_balance_after(frm);
    },
    total_leave_days(frm) {
        set_leave_balance_after(frm);
    },


    // Leave types that should not appear in the "Allocated Leaves" table

    refresh(frm) {
        add_recall_button(frm);

        handle_cancel_button(frm);

        let status_to_show =
            frm.doc.custom_approval_status;

        if (
            frm.is_new() &&
            !status_to_show
        ) {
            frm.set_value(
                "custom_approval_status",
                "Open"
            );
        }

        apply_custom_status_indicator(frm);

        handle_medical_certificate_flag(frm);
        add_medical_certificate_selection(frm);
        handle_eligibility_warnings_badge(frm);

        frm.set_query("leave_type", function() {
            return {
                query: "orion_erp.orion_erp.validations.leave_application.get_leave_types_for_employee",
                filters: { employee: frm.doc.employee, from_date: frm.doc.from_date }
            };
        });

        if (!frm.doc.employee) {
            return;
        }

        let current_user =
            frappe.session.user;

        let is_employee =
            frm.doc.custom_employee_user_id === current_user;

        handle_submit_button(frm);

        const is_assigned_approver = get_approval_flow(frm.doc).some(
            row => frm.doc[row.approver_field] === current_user
        );
        if (frm.doc.custom_sent_for_approval && is_employee && !is_assigned_approver && !frm.is_new()) {
            frm.disable_save();
            frm.page.clear_primary_action();

            frm.fields.forEach(function(field) {
                if (field.df.fieldname && !field.df.read_only) {
                    frm.set_df_property(field.df.fieldname, "read_only", 1);
                }
            });
            frm.set_df_property("custom_medical_certificate", "read_only", 0);
        }

        const active_flow = get_approval_flow(frm.doc);
        APPROVAL_FLOW.filter(row => !active_flow.includes(row)).forEach(row => {
            frm.toggle_display(row.approver_field, false);
            frm.toggle_display(row.status_field, false);
            frm.set_df_property(row.status_field, "read_only", 1);
        });

        function get_previous_active_status(idx) {
            for (let i = idx - 1; i >= 0; i--) {
                if (frm.doc[active_flow[i].approver_field]) {
                    return frm.doc[active_flow[i].status_field];
                }
            }
            return null;
        }

        let is_override = is_leave_override_user(frm);

        active_flow.forEach((row, index) => {

            let approver =
                frm.doc[row.approver_field];

            let visible = false;


            if (is_employee && approver !== current_user) {

                visible = true;

            } else if (
                current_user === "Administrator"
            ) {

                visible = true;


            } else if (is_override) {

                visible = true;

            } else if (
                approver === current_user
            ) {

                // First approver
                if (index === 0) {

                    visible = true;

                // Next approvers
                } else {

                    let previous_status =
                        get_previous_active_status(index);

                    if (
                        previous_status === "Approved"
                    ) {

                        visible = true;
                    }
                }
            }


            frm.toggle_display(
                row.approver_field,
                visible
            );

            frm.toggle_display(
                row.status_field,
                visible
            );

            let read_only = true;

            // Override users can edit any status
            if (is_override && !is_employee) {

                read_only = false;

            // Only current approver editable
            } else if (
                approver === current_user
            ) {

                // First approver
                if (index === 0) {

                    read_only = false;

                // Next approvers
                } else {

                    let previous_status =
                        get_previous_active_status(index);

                    if (
                        previous_status === "Approved"
                    ) {

                        read_only = false;
                    }
                }
            }

            // Employees cannot edit another approver's status.
            if (is_employee && approver !== current_user) {

                read_only = true;
            }

            // Administrator editable
            if (
                current_user === "Administrator"
            ) {

                read_only = false;
            }
            frm.set_df_property(
                row.status_field,
                "read_only",
                read_only
            );

            // Approver fields always readonly
            frm.set_df_property(
                row.approver_field,
                "read_only",
                1
            );

        });

        set_leave_balance_after(frm);
        frm.refresh_fields();




    }
});


function handle_eligibility_warnings_badge(frm) {
    $(".eligibility-warning-flag").remove();

    if (frm.doc.custom_eligibility_warnings) {
        let badge = `
        <span
            class="eligibility-warning-flag indicator-pill orange"
            style="
                margin-left:8px;
                white-space:nowrap;
                display:inline-flex;
                align-items:center;
                cursor: pointer;
            "
            title="${__(frm.doc.custom_eligibility_warnings)}"
        >
            ${__("Eligibility Warning")}
        </span>
    `;
        function tryInsertBadge() {
            if ($(".eligibility-warning-flag").length) return;
            let indicator = $(frm.page.wrapper)
                .find(".indicator-pill")
                .not(".medical-cert-flag")
                .not(".eligibility-warning-flag")
                .first();
            if (indicator.length) {
                indicator.after(badge);
                $(".eligibility-warning-flag").on("click", function() {
                    frappe.msgprint({
                        title: __("Eligibility Warnings"),
                        indicator: "orange",
                        message: frm.doc.custom_eligibility_warnings
                    });
                });
            }
        }
        tryInsertBadge();
    }
}



function add_recall_button(frm) {
    // if (frm.doc.docstatus !== 1 || frm.doc.status !== "Approved") return;
    if (!frappe.user.has_role(["HR Manager", "HR User"])) return;

    frm.add_custom_button(__("Recall From Leave"), () => {
        frappe.prompt([
            { fieldname: "rejoin_date", fieldtype: "Date", label: "Rejoining Date",
              reqd: 1, description: "First day back at work" },
            { fieldname: "monthly_salary", fieldtype: "Currency", label: "Monthly Salary",
              description: "Leave empty to use the Vacation Settlement salary" },
        ], v => frappe.call({
            method: "orion_erp.orion_erp.validations.leave_application.advance_paid.recall_leave",
            args: { docname: frm.doc.name, rejoin_date: v.rejoin_date, monthly_salary: v.monthly_salary },
            callback(r) {
                if (r.exc) return;
                frappe.show_alert({ message: __("{0} days returned to balance", [r.message.returned]),
                                    indicator: "green" });
                frm.reload_doc();
            },
        }), __("Recall From Leave"), __("Recall"));
    });
}




function handle_medical_certificate_flag(frm) {

    $(".medical-cert-flag").remove();

    if (!frm.doc.leave_type) return;

    frappe.call({
        method: "frappe.client.get_value",
        args: {
            doctype: "Leave Type",
            filters: {
                name: frm.doc.leave_type
            },
            fieldname: [
                "custom_medical_certificate_required",
                "custom_medical_certificate_required_by"
            ]
        },
        callback: function (r) {

            if (!r.message) return;

            update_medical_certificate_badge(
                frm,
                r.message.custom_medical_certificate_required,
                r.message.custom_medical_certificate_required_by
            );
        }
    });
}


function update_medical_certificate_badge(frm, required, hrs) {

    $(".medical-cert-flag").remove();

    if (
        !required ||
        frm.doc.custom_medical_certificate
    ) {
        return;
    }

    let label = __("Med. Cert Pending");

    let badge = `
    <span
        class="medical-cert-flag indicator-pill orange"
        style="
            margin-left:8px;
            white-space:nowrap;
            display:inline-flex;
            align-items:center;
        "
    >
        ${label}
    </span>
`;

    function tryInsertBadge() {

        if ($(".medical-cert-flag").length) return;

        let indicator = $(frm.page.wrapper)
            .find(".indicator-pill")
            .not(".medical-cert-flag")
            .first();

        if (indicator.length) {
            indicator.after(badge);
        }
    }

    tryInsertBadge();
}


function validate_all_approvals(frm) {

    let pending_approvals = [];

    get_approval_flow(frm.doc).forEach((row) => {

        let approver =
            frm.doc[row.approver_field];

        let status =
            frm.doc[row.status_field];

        // Only active approvers
        if (approver) {

            if (status !== "Approved") {

                pending_approvals.push(
                    row.status_field
                );
            }
        }
    });

    // Prevent submit
    if (pending_approvals.length) {

        frappe.throw(
            __(
                "Only Leave Applications with all approvers status as 'Approved' can be submitted."
            )
        );
    }
}


function handle_submit_button(frm) {

    let current_user = frappe.session.user;

    let is_employee =
        frm.doc.custom_employee_user_id === current_user;

    let is_initiator = is_employee || frm.doc.owner === current_user;

    let is_sent =
        frm.doc.custom_sent_for_approval || frm.doc.custom_approval_status !== "Open";

    let is_assigned_approver = get_approval_flow(frm.doc).some(
        row => frm.doc[row.approver_field] === current_user
    );

    let can_submit = false;

    if (frm.doc.custom_approval_status === "Cancelled" || frm.doc.status === "Cancelled") {
        _refresh_submit_button(frm, false, is_initiator, is_sent);
        return;
    }

    if (current_user === "Administrator") {
        can_submit = true;
    }

    let active_approvers = get_approval_flow(frm.doc).filter(
        row => frm.doc[row.approver_field]
    );

    if (active_approvers.length) {

        let last_row =
            active_approvers[
                active_approvers.length - 1
            ];

        let last_approver =
            frm.doc[last_row.approver_field];

        let all_previous_approved = true;

        for (
            let i = 0;
            i < active_approvers.length - 1;
            i++
        ) {

            let status =
                frm.doc[
                    active_approvers[i]
                    .status_field
                ];

            if (status !== "Approved") {

                all_previous_approved = false;
                break;
            }
        }

        let last_status =
            frm.doc[last_row.status_field];

        // Last approver can submit
        if (
            current_user === last_approver &&
            all_previous_approved &&
            last_status === "Approved"
        ) {

            can_submit = true;
        }

        // All approved - override users can submit
        let all_approved = active_approvers.every(
            row => frm.doc[row.status_field] === "Approved"
        );

        if (all_approved && !can_submit) {
            let is_override = is_leave_override_user(frm);
            if (is_override) {
                can_submit = true;
            }
        }
    }

    _refresh_submit_button(frm, can_submit, is_initiator && !(is_sent && is_assigned_approver), is_sent);
}

function _refresh_submit_button(frm, can_submit, is_employee, is_sent) {

    frm.page.clear_primary_action();

    if (frm.is_new()) {
        frm.enable_save();
        frm.page.set_primary_action(
            __("Save"),
            () => frm.save()
        );
        return;
    }

    if (frm.doc.docstatus !== 0) {
        frm.disable_save();
        return;
    }

    if (frm.doc.custom_approval_status === "Cancelled") {
        frm.disable_save();
        return;
    }

    // Admin / approver with submit permission
    if (can_submit) {
        frm.enable_save();
        frm.page.set_primary_action(
            __("Submit"),
            () => frm.save("Submit")
        );
        return;
    }

    // Employee with sent doc: disable save and hide actions
    if (is_employee && is_sent) {
        frm.disable_save();
        return;
    }

    // Employee with draft (not sent): Send for Approval as primary + Save enabled
    if (is_employee && !is_sent) {
        frm.enable_save();
        frm.page.set_primary_action(
            __("Send for Approval"),
            () => {
                frappe.confirm(
                    __("Are you sure you want to send this Leave Application for approval?"),
                    () => {
                        var after_save = function() {
                            frappe.call({
                                method: "orion_erp.orion_erp.validations.leave_application.send_for_approval",
                                args: { docname: frm.doc.name },
                                callback: (r) => {
                                    if (r.message) {
                                        frappe.show_alert({
                                            message: __("Leave Application has been sent for approval."),
                                            indicator: "green"
                                        });
                                        frm.reload_doc();
                                    }
                                }
                            });
                        };
                        if (frm.is_dirty()) {
                            frm.save(null, after_save);
                        } else {
                            after_save();
                        }
                    }
                );
            }
        );
        return;
    }

    // Other users (approvers): show Save
    frm.enable_save();
    frm.page.set_primary_action(
        __("Save"),
        () => frm.save()
    );
}

function handle_cancel_button(frm) {
    $(".btn-cancel-leave").remove();

    if (frm.is_new()) return;

    if (frm.doc.docstatus !== 0) return;

    if (frm.doc.status === "Cancelled") return;

    if (!frm.doc.from_date) return;

    let today = frappe.datetime.nowdate();
    if (today >= frm.doc.from_date) return;

    if (frm.doc.custom_employee_user_id !== frappe.session.user && frm.doc.owner !== frappe.session.user && frappe.session.user !== "Administrator") return;

    frappe.db.get_value("Leave Application", frm.doc.name, "name", function(r) {
        if (!r) return;

        frm.add_custom_button(
            __("Cancel Leave"),
            function() {
                frappe.confirm(
                    __("Are you sure you want to cancel this leave application?"),
                    function() {
                        frappe.call({
                            method: "orion_erp.orion_erp.validations.leave_application.cancel_draft_leave",
                            args: { docname: frm.doc.name },
                            callback: function(r) {
                                if (r.message) {
                                    frappe.show_alert({
                                        message: __("Leave application has been cancelled."),
                                        indicator: "green"
                                    });
                                    frm.reload_doc();
                                }
                            }
                        });
                    }
                );
            }
        );
    });
}


function get_indicator_color(status) {

    if (
        status === "Approved" ||
        status === "Fully Approved"
    ) {

        return "green";
    }

    if (
        status === "Rejected"
    ) {

        return "red";
    }

    if (
        status === "Cancelled"
    ) {

        return "red";
    }

    if (
        status === "Open" ||
        status.startsWith("Pending Approval") ||
        status === "Submit Pending"
    ) {

        return "orange";
    }

    return "blue";
}

function apply_custom_status_indicator(frm) {

    let status =
        frm.doc.custom_approval_status || "Open";

    frm.page.set_indicator(
        status,
        get_indicator_color(status)
    );

    let field = frm.get_field("custom_approval_status");
    if (field && field.$wrapper) {
        field.$wrapper.find(".control-value, .like-disabled-input")
            .removeClass("green red orange blue")
            .addClass("indicator-pill " + get_indicator_color(status));
    }
}

function set_leave_balance_after(frm) {
    let balance = flt(frm.doc.leave_balance);
    let days = flt(frm.doc.total_leave_days);
    if (balance && days) {
        frm.set_value("custom_leave_balance_after", balance - days);
    } else if (balance) {
        frm.set_value("custom_leave_balance_after", balance);
    } else {
        frm.set_value("custom_leave_balance_after", 0);
    }
}

// Replace the native balance event so its asynchronous response cannot overwrite
// the forecast. Retain native handlers for other leave types.
const native_leave_balance_handlers = [...frappe.ui.form.get_event_handler_list("Leave Application", "get_leave_balance")];
frappe.ui.form.off("Leave Application", "get_leave_balance");
frappe.ui.form.on("Leave Application", {
    get_leave_balance: refresh_projected_leave_balance,
    refresh: refresh_projected_leave_balance,
    half_day: refresh_projected_leave_balance,
    half_day_date: refresh_projected_leave_balance
});

function refresh_projected_leave_balance(frm) {
    const fields = ["custom_current_leave_balance", "custom_projected_leave_accrual", "custom_pending_leave_reserved"];
    if (!frm.doc.employee || !frm.doc.leave_type || !frm.doc.from_date || !frm.doc.to_date) {
        fields.forEach(field => frm.toggle_display(field, false));
        return;
    }
    const args = {
        employee: frm.doc.employee,
        leave_type: frm.doc.leave_type,
        from_date: frm.doc.from_date,
        to_date: frm.doc.to_date,
        application: frm.is_new() ? null : frm.doc.name,
        half_day: frm.doc.half_day,
        half_day_date: frm.doc.half_day_date
    };
    return frappe.call({
        method: "orion_erp.orion_erp.overrides.leave_application.get_projected_leave_balance",
        args: { ...args, display_only: 1 },
        callback(r) {
            if (Object.keys(args).some(key => key !== "application" && frm.doc[key] !== args[key])) return;
            if (r.exc) return;
            if (r.message && r.message.projection_error) {
                fields.forEach(field => frm.toggle_display(field, false));
                frm.set_df_property("leave_balance", "description", r.message.projection_error);
                return;
            }
            fields.forEach(field => frm.toggle_display(field, !!r.message));
            if (!r.message) {
                frm.set_df_property("leave_balance", "label", __("Leave Balance"));
                frm.set_df_property("leave_balance", "description", "");
                return native_leave_balance_handlers.reduce(
                    (previous, handler) => previous.then(() => handler(frm)), Promise.resolve());
            }
            frm.set_df_property("leave_balance", "label", r.message.next_period_start
                ? __("Projected Leave Balance for Selected Dates") : __("Projected Leave Balance at Leave Start"));
            const carryPolicy = r.message.carry_forward_limit
                ? __("Carry-forward policy limit: {0} days.", [r.message.carry_forward_limit])
                : __("Unused accrued leave carries forward in full.");
            frm.set_df_property("leave_balance", "description", r.message.next_period_start
                ? __("This request crosses the annual leave year on {0}: {1} days requested before it and {2} after it. The next-year portion has {3} days available, including {4} days projected carry-forward. {5} Each portion must have sufficient balance.", [r.message.next_period_start, r.message.current_period_requested, r.message.next_period_requested, r.message.next_period_balance, r.message.projected_carry_forward, carryPolicy])
                : r.message.projected_carry_forward !== undefined
                ? __("Next annual leave year: {0} days projected carry-forward. {1} Expected new accrual and other pending requests are included; no future credits have been posted.", [r.message.projected_carry_forward, carryPolicy])
                : __("Includes expected accrual; approved and other pending requests are deducted. Actual accrual remains subject to normal posting."));
            frm.set_df_property("custom_projected_leave_accrual", "label", r.message.next_period_start
                ? __("Expected Accrual Through Leave-Year Transition") : __("Expected Accrual Before Leave Starts"));
            frm.set_df_property("custom_projected_leave_accrual", "description", r.message.next_period_start
                ? __("Forecast through the annual leave-year boundary on {0}, including the closing service month's credit. Actual credits still require the normal accrual process.", [r.message.next_period_start])
                : __("Forecast only; actual credits still require the normal accrual process."));
            Object.assign(frm.doc, {
                leave_balance: r.message.projected_balance,
                custom_current_leave_balance: r.message.current_balance,
                custom_projected_leave_accrual: r.message.projected_accrual,
                custom_pending_leave_reserved: r.message.pending_reserved,
                custom_leave_balance_after: flt(r.message.projected_balance) - flt(frm.doc.total_leave_days)
            });
            frm.refresh_fields(["leave_balance", ...fields, "custom_leave_balance_after"]);
        }
    });
}


function add_medical_certificate_selection(frm) {
    if (frm.is_new() || frm.doc.docstatus === 2 || !frm.doc.leave_type) return;
    const leave_type = frm.doc.leave_type;
    frappe.call({
        method: "frappe.client.get_value",
        args: { doctype: "Leave Type", filters: { name: leave_type },
            fieldname: "custom_medical_certificate_required" },
        callback(r) {
            if (frm.doc.leave_type !== leave_type || !r.message ||
                !r.message.custom_medical_certificate_required) return;
            frm.add_custom_button(__("Select Medical Certificate"), () => {
                const dialog = new frappe.ui.Dialog({
                    title: __("Select Medical Certificate"),
                    fields: [{ fieldname: "file_name", fieldtype: "Link", options: "File",
                        label: __("Existing Attachment"), reqd: 1,
                        get_query: () => ({ filters: { attached_to_doctype: "Leave Application",
                            attached_to_name: frm.doc.name } }) }],
                    primary_action_label: __("Use as Medical Certificate"),
                    primary_action(values) {
                        frappe.call({
                            method: "orion_erp.orion_erp.services.medical_certificate.select_medical_certificate",
                            args: { application: frm.doc.name, file_name: values.file_name },
                            callback(r) {
                                if (r.exc) return;
                                dialog.hide();
                                frm.reload_doc();
                            }
                        });
                    }
                });
                dialog.show();
            });
        }
    });
}
