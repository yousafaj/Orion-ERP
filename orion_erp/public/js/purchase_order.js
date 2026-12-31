frappe.ui.form.on('Purchase Order', {
    refresh(frm) {
        fetch_from_material_request(frm);
        toggle_print(frm);
    }

});



async function fetch_from_material_request(frm) {
    if (!frm.is_new()) return;

    // Material Request linked in the item rows
    const row = (frm.doc.items || []).find(d => d.material_request);
    if (!row) return;

    const { message: mr } = await frappe.db.get_value(
        'Material Request',
        row.material_request,
        ['custom_supplier', 'custom_quotation_reference']
    );
    if (!mr) return;

    if (mr.custom_supplier && !frm.doc.supplier) {
        await frm.set_value('supplier', mr.custom_supplier);
    }

    if (mr.custom_quotation_reference && !frm.doc.custom_reference) {
        await frm.set_value('custom_reference', mr.custom_quotation_reference);
    }
}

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