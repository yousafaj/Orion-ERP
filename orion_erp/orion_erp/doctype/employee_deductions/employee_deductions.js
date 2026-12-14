frappe.ui.form.on('Employee Deductions', {
    refresh(frm) {
        frm.add_custom_button(__('Add Installment Plan'), () => open_plan(frm));
        load_status(frm);
    },
    employee(frm) {
        if (!frm.is_new() || !frm.doc.employee) return;
        frappe.db.get_value('Employee Deductions', {employee: frm.doc.employee}, 'name')
            .then(r => {
                if (r.message && r.message.name) {
                    frappe.set_route('Form', 'Employee Deductions', r.message.name);
                }
            });
    },

    deduction_details_remove(frm) { set_totals(frm); },

    deduction_details_before_remove(frm, cdt, cdn) {
        const row = locals[cdt][cdn];
        if (row.status === 'Deducted') {
            frappe.throw(__('Row {0} is already deducted in a salary slip and cannot be removed', [row.idx]));
        }
    }



});

function load_status(frm) {
    const rows = frm.doc.deduction_details || [];
    const names = rows.map(r => r.additional_salary).filter(Boolean);
    if (!names.length) { render_summary(frm); return; }
    frappe.call({
        method: 'orion_erp.orion_erp.doctype.employee_deductions.employee_deductions.get_deduction_status',
        args: {names: JSON.stringify(names)},
        callback(r) {
            const map = r.message || {};
            rows.forEach(row => {
                row.status = row.additional_salary
                    ? (map[row.additional_salary] || 'Pending') : 'Not saved yet';
            });
            frm.refresh_field('deduction_details');
            render_summary(frm);
        }
    });
}

function render_summary(frm) {
    set_totals(frm);  
    lock_deducted_rows(frm);                     
    const rows = frm.doc.deduction_details || [];
    const groups = {};
    rows.forEach(r => {
        const key = r.fine_no || (r.salary_component + '|' + r.fine_total);
        (groups[key] = groups[key] || []).push(r);
    });

    const color = s => s === 'Deducted' ? 'green' : (s === 'Pending' ? 'orange' : 'gray');
    let html = '';
    Object.values(groups).forEach(list => {
        const f = list[0];
        const total = flt(f.fine_total);
        const paid = list.filter(r => r.status === 'Deducted')
                         .reduce((s, r) => s + flt(r.amount), 0);
        const remaining = total - paid;
        html += `<div style="border:1px solid var(--border-color);border-radius:8px;
                    padding:12px;margin-bottom:12px">
            <div style="font-weight:600;font-size:14px">${f.salary_component}
                ${f.reason ? ' (' + frappe.utils.escape_html(f.reason) + ')' : ''}</div>
            <div style="margin:6px 0">
                Fine Total: <b>${format_currency(total)}</b> &nbsp;|&nbsp;
                Paid: <b style="color:green">${format_currency(paid)}</b> &nbsp;|&nbsp;
                Remaining: <b style="color:${remaining > 0 ? 'red' : 'green'}">
                    ${format_currency(remaining)}</b>
            </div>
            <table class="table table-sm" style="margin:0">
                <tr><th>Installment</th><th>Payroll Date</th>
                    <th style="text-align:right">Amount</th><th>Status</th></tr>
                ${list.map((r, i) => `<tr>
                    <td>${r.installment || (i + 1) + ' of ' + list.length}</td>
                    <td>${frappe.datetime.str_to_user(r.payroll_date)}</td>
                    <td style="text-align:right">${format_currency(r.amount)}</td>
                    <td><span class="indicator-pill ${color(r.status)}">
                        ${r.status || 'Not saved yet'}</span></td></tr>`).join('')}
            </table></div>`;
    });

        if (!frm.fields_dict.summary_html) return;
    frm.fields_dict.summary_html.$wrapper.html(
        html || '<p class="text-muted">No deductions or additions yet.</p>');
    // frm.fields_dict.summary_html.$wrapper.html(
    //     html || '<p class="text-muted">No deductions or additions yet.</p>');
}

function open_plan(frm) {
    const d = new frappe.ui.Dialog({
        title: 'Add Installment Plan',
        fields: [
            {label: 'Salary Component', fieldname: 'component', fieldtype: 'Link',
             options: 'Salary Component', reqd: 1},
            {label: 'Reason', fieldname: 'reason', fieldtype: 'Data'},
            {label: 'Total Amount', fieldname: 'total', fieldtype: 'Currency', reqd: 1},
            {label: 'Number of Installments', fieldname: 'n', fieldtype: 'Int',
             reqd: 1, default: 2},
            {label: 'First Payroll Date', fieldname: 'start', fieldtype: 'Date',
             reqd: 1, default: frappe.datetime.month_end()},
        ],
        primary_action_label: 'Add Rows',
        primary_action(v) {
            if (v.n < 1 || v.total <= 0) {
                frappe.msgprint('Enter a valid total and number of installments');
                return;
            }
            d.hide();   // close the popup first

            const rows = frm.doc.deduction_details || [];
            const fineNo = Math.max(0, ...rows.map(r => r.fine_no || 0)) + 1;
            const base = Math.floor((v.total / v.n) * 100) / 100;
            let left = flt(v.total, 2);

            for (let i = 0; i < v.n; i++) {
                const amt = (i === v.n - 1) ? flt(left, 2) : base;
                left = flt(left - amt, 2);
                const row = frm.add_child('deduction_details');
                row.salary_component = v.component;
                row.reason = v.reason;
                row.fine_total = v.total;
                row.fine_no = fineNo;
                row.installment = `${i + 1} of ${v.n}`;
                // first row = the date you chose, next rows = same date in the following months
                row.payroll_date = moment(v.start).add(i, 'months').format('YYYY-MM-DD');
                row.amount = amt;
                row.status = 'Not saved yet';
            }
            frm.dirty();
            frm.refresh_field('deduction_details');
            render_summary(frm);
        }
    });
    d.show();
}



// Rebalance the installments when one amount is edited
frappe.ui.form.on('Deduction Addition details', {
    amount(frm, cdt, cdn) {
        rebalance(frm, locals[cdt][cdn]);
        set_totals(frm);                   // <-- add this line
    },
    deduction_details_remove(frm) { set_totals(frm); },
    form_render(frm, cdt, cdn) {
        const row = locals[cdt][cdn];
        if (row.status !== 'Deducted') return;

        const gr = frm.fields_dict.deduction_details.grid.grid_rows_by_docname[cdn];
        if (!gr || !gr.grid_form) return;

        // make every field in the row form read only
        Object.values(gr.grid_form.fields_dict).forEach(f => {
            f.df.read_only = 1;
            f.refresh();
        });

        // hide the buttons that change the row
        gr.grid_form.wrapper
            .find('.grid-delete-row, .grid-insert-row, .grid-insert-row-below, .grid-duplicate-row, .grid-move-row')
            .hide();
    },

    amount(frm, cdt, cdn) {
        rebalance(frm, locals[cdt][cdn]);
        set_totals(frm);
    }

});

function group_key(r) {
    return r.fine_no || (r.salary_component + '|' + r.fine_total);
}

function rebalance(frm, edited) {
    if (frm._rebalancing) return;
    const total = flt(edited.fine_total);
    if (!total) return;                       // row added by hand, not from a plan

    const group = (frm.doc.deduction_details || [])
        .filter(r => group_key(r) === group_key(edited));
    const pos = group.findIndex(r => r.name === edited.name);

    // rows up to the edited one, and any already deducted, stay as they are
    const later = group.slice(pos + 1).filter(r => r.status !== 'Deducted');
    const fixed = group.filter(r => !later.includes(r));
    const fixedSum = fixed.reduce((s, r) => s + flt(r.amount), 0);
    const remaining = flt(total - fixedSum, 2);

    if (!later.length) {
        if (Math.abs(remaining) > 0.005) {
            frappe.show_alert({
                message: __('Installments differ from the Fine Total by {0}',
                    [format_currency(remaining)]),
                indicator: 'orange'
            });
        }
        return;
    }
    if (remaining < 0) {
        frappe.msgprint(__('This amount is more than the remaining Fine Total'));
        return;
    }

    frm._rebalancing = true;
    const base = Math.floor((remaining / later.length) * 100) / 100;
    let left = remaining;
    later.forEach((r, i) => {
        r.amount = (i === later.length - 1) ? flt(left, 2) : base;
        left = flt(left - r.amount, 2);
    });
    frm.refresh_field('deduction_details');
    render_summary(frm);
    frm._rebalancing = false;
}


function set_totals(frm) {
    const rows = frm.doc.deduction_details || [];
    const groups = {};
    let paid = 0;

    rows.forEach(r => {
        const key = r.fine_no || (r.salary_component + '|' + r.fine_total);
        const g = groups[key] = groups[key] || {total: flt(r.fine_total), sum: 0};
        g.sum += flt(r.amount);
        if (r.status === 'Deducted') paid += flt(r.amount);
    });

    // use the fine total; for rows added by hand (no fine total) use the row amounts
    const total = Object.values(groups).reduce((s, g) => s + (g.total || g.sum), 0);

    // set without marking the form as changed
    frm.doc.paid_amount = paid;
    frm.doc.remaining_balance = flt(total - paid, 2);
    frm.refresh_field('paid_amount');
    frm.refresh_field('remaining_balance');
}

function lock_deducted_rows(frm) {
    const grid = frm.fields_dict.deduction_details.grid;
    if (!grid || !grid.grid_rows_by_docname) return;

    (frm.doc.deduction_details || []).forEach(row => {
        const gr = grid.grid_rows_by_docname[row.name];
        if (!gr) return;
        const locked = row.status === 'Deducted';
        // every field you don't want changed once deducted
        gr.toggle_editable(
            ['salary_component', 'reason', 'amount', 'payroll_date', 'fine_total'],
            !locked
        );
    });
}