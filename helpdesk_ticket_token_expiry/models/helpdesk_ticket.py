from datetime import timedelta

from odoo import api, fields, models


class HelpdeskTicket(models.Model):
    _inherit = "helpdesk.ticket"

    token_expiration = fields.Datetime(
        readonly=True,
        copy=False,
    )

    @api.model
    def _get_token_expiration_days(self):
        value = (
            self.env["ir.config_parameter"]
            .sudo()
            .get_param(
                "helpdesk_ticket_token_expiry.expiration_days",
                "30",
            )
        )
        try:
            return max(int(value), 0)
        except (TypeError, ValueError):
            return 30

    @api.model
    def _get_token_expiration_date(self):
        return fields.Datetime.now() + timedelta(days=self._get_token_expiration_days())

    def _is_anonymous_sender(self):
        self.ensure_one()
        return not self.sudo().partner_id.user_ids

    def _set_token_expiration(self):
        tickets = self.filtered(
            lambda t: not t.token_expiration and t._is_anonymous_sender()
        )
        if tickets:
            tickets.sudo().write(
                {"token_expiration": self._get_token_expiration_date()}
            )

    @api.model_create_multi
    def create(self, vals_list):
        tickets = super().create(vals_list)
        tickets._set_token_expiration()
        return tickets

    def write(self, vals):
        res = super().write(vals)
        # Tickets created before the module was installed
        if vals.get("access_token"):
            self._set_token_expiration()
        return res
