# Copyright 2025 Onestein - Anjeel Haria
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models
from odoo.tools import email_normalize


class HelpdeskTicket(models.Model):
    _inherit = "helpdesk.ticket"

    def _message_post_after_hook(self, message, msg_vals):
        """Change status of ticket if the required conditions are satisfied"""
        public_user = self.env.ref("base.public_user")
        if (
            self
            and self.env.user.partner_id.id
            in (self.partner_id.id, public_user.partner_id.id)
            and self.team_id.autoupdate_ticket_stage
            and self.stage_id in self.team_id.autopupdate_src_stage_ids
        ):
            self.sudo().stage_id = self.team_id.autopupdate_dest_stage_id.id
        return super()._message_post_after_hook(message, msg_vals)

    def _should_update_stage_on_incoming_email(self, email_from):
        """Determine whether an incoming email should update the ticket stage.

        The current stage and team configuration are checked by
        `_change_ticket_status_via_mail()` before calling this method.
        """
        self.ensure_one()
        ticket_email = email_normalize(
            self.partner_email or self.partner_id.email or ""
        )
        return bool(ticket_email and ticket_email == email_from)

    def message_update(self, msg, update_vals=None):
        self._change_ticket_status_via_mail(msg)
        return super().message_update(msg, update_vals=update_vals)

    def _skip_ticket_stage_update_from_autoreply(self):
        """Return True to suppress stage updates triggered by auto-reply emails.

        Override in integration modules to implement auto-reply detection.
        Returns False by default so no update is suppressed.
        """
        return False

    def _change_ticket_status_via_mail(self, msg):
        # We use sudo to prevent access errors if this method is accessed as a result
        # of changes done by a user who does not have sufficient permissions to access
        # certain fields, restricted records, or modify the ticket.
        # This method already did this previously when it was in mail.thread.
        self = self.sudo()
        if self._skip_ticket_stage_update_from_autoreply() or not (
            self.team_id.autoupdate_ticket_stage
            and self.stage_id in self.team_id.autopupdate_src_stage_ids
        ):
            return
        email_from = msg.get("email_from")
        if email_from:
            email_from = email_normalize(email_from)
        update_stage = self._should_update_stage_on_incoming_email(email_from)
        if update_stage:
            self.stage_id = self.team_id.autopupdate_dest_stage_id
