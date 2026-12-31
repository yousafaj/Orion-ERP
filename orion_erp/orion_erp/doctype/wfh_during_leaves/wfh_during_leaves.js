frappe.ui.form.on('WFH During Leaves', {
    from_date: set_days,
    to_date: set_days
});

function set_days(frm) {
    const { from_date, to_date } = frm.doc;
    let days = 0;
    if (from_date && to_date) {
        if (to_date < from_date) {
            frappe.msgprint(__('To Date cannot be before From Date.'));
        } else {
            days = frappe.datetime.get_day_diff(to_date, from_date) + 1;
        }
    }
    frm.set_value('noof_days', days);
}