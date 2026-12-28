from erpnext.stock.doctype.material_request.material_request import MaterialRequest


class CustomMaterialRequest(MaterialRequest):
	def on_update(self):
		if self.get_doc_before_save():
			super().on_update()