from odoo import http
from odoo.http import request

from odoo.addons.helpdesk_mgmt.controllers.main import HelpdeskTicketController


class HelpdeskTicketControllerTypes(HelpdeskTicketController):
    def _get_types(self):
        company = request.env.company
        type_model = http.request.env["helpdesk.ticket.type"]
        return (
            type_model.with_company(company).search(
                [("active", "=", True), ("show_in_portal", "=", True)]
            )
            if company.helpdesk_mgmt_portal_type
            else type_model
        )

    def _get_create_new_ticket_values(self, **kw):
        company = request.env.company
        values = super()._get_create_new_ticket_values(**kw)
        values["types"] = self._get_types()
        values["ticket_type_id_required"] = (
            company.helpdesk_mgmt_portal_type_id_required
        )
        return values

    def _prepare_submit_ticket_vals(self, **kw):
        vals = super()._prepare_submit_ticket_vals(**kw)
        type_id = kw.get("type")
        if not type_id or not request.env.company.helpdesk_mgmt_portal_type:
            return vals
        try:
            type_id = int(type_id)
        except (TypeError, ValueError):
            return vals
        ticket_type = self._get_types().filtered(lambda t: t.id == type_id)
        if ticket_type:
            vals["type_id"] = ticket_type.id
        return vals
