frappe.ui.form.on("Interview", {
    custom_dob(frm) {   // change to the real DoB fieldname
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
});