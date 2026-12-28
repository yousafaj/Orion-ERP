import frappe
from frappe_s3_attachment import controller


def is_certificate(key):
    marker = f"?key={key}&file_name="
    for parent in ("Employee", "Visa Processing"):
        field = "custom_certificates" if parent == "Employee" else "certificates"
        child = frappe.get_meta(parent).get_field(field).options
        urls = frappe.get_all(
            child,
            filters={"parenttype": parent, "parentfield": field, "attachment": ["like", f"%{key}%"]},
            pluck="attachment",
        )
        if any(marker in url for url in urls):
            return True
    return False


@frappe.whitelist()
def generate_file(key=None, file_name=None):
    if key and frappe.has_permission("Pre-Employment Training", "write") and is_certificate(key):
        frappe.local.response["type"] = "redirect"
        frappe.local.response["location"] = controller.S3Operations().get_url(key, file_name)
        return

    # everyone else and every other file: the normal permission check
    return controller.generate_file(key=key, file_name=file_name)