#    Copyright (C) 2020 GARCO Consulting <www.garcoconsulting.es>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models
from odoo.fields import Domain


class HelpdeskTicket(models.Model):
    _inherit = "helpdesk.ticket"

    def _get_sla_ticket_domain(self):
        domain = super()._get_sla_ticket_domain()
        domain += Domain("company_id", "in", [False, self.company_id.id])
        if self.type_id:
            domain += Domain.OR(
                (
                    Domain("type_ids", "=", False),
                    Domain("type_ids", "in", self.type_id.ids),
                )
            )
        else:
            domain += Domain("type_ids", "=", False)
        return domain

    def refresh_sla(self):
        self.ensure_one()
        self.check_access("write")
        slas = self._get_sla()
        obsolete = self.ticket_sla_ids.filtered(lambda line: line.sla_id not in slas)
        # Only remove obsolete derived assignments on a ticket the user can edit.
        obsolete.sudo().unlink()
        return super().refresh_sla()
