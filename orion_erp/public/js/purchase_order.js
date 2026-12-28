frappe.ui.form.on('Purchase Order', {
    refresh(frm) {
        toggle_print(frm);
    }
});

function toggle_print(frm) {
    // block printing from the menu and Ctrl+P
    if (!frm._original_print_doc) {
        frm._original_print_doc = frm.print_doc.bind(frm);
        frm.print_doc = () => {
            if (frm.doc.workflow_state !== 'Approved') {
                frappe.msgprint(__('You can print only after the Purchase Order is approved.'));
                return;
            }
            frm._original_print_doc();
        };
    }

    // show or hide the printer icon and menu item
    setTimeout(() => {
        const show = frm.doc.workflow_state === 'Approved';
        frm.page.wrapper
            .find('[data-original-title="Print"], [title="Print"]')
            .toggle(show);
        frm.page.wrapper
            .find('.menu-item-label[data-label="Print"]')
            .closest('li')
            .toggle(show);
    }, 200);
}