frappe.ui.form.on("Request for Quotation", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(
			__("Exportar XML Bionexo"),
			() => {
				open_url_post(
					"/api/method/integracoes_customizadas.bionexo.export_xml.export_request_for_quotation_bionexo_xml",
					{ request_for_quotation: frm.doc.name }
				);
			},
			__("Actions")
		);
		if (frm.doc.docstatus === 1) {
			frm.add_custom_button(
				__("Importar PDF Bionexo"),
				() => {
					frappe.new_doc("Integ Bionexo Import", {
						request_for_quotation: frm.doc.name,
					});
				},
				__("Actions")
			);
		}
		frm.add_custom_button(
			__("Mapa de Preços"),
			() => {
				// route_options é aplicado pelo próprio query-report ao carregar; set_filter_value
				// logo após set_route corria contra o carregamento e falhava na primeira abertura.
				frappe.set_route("query-report", "Integ RFQ Price Map", {
					request_for_quotation: frm.doc.name,
				});
			},
			__("View")
		);
	},
});
