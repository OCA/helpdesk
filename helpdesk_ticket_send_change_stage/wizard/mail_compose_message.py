# Copyright 2026 Nitrokey GmbH
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import api, fields, models


class MailComposeMessage(models.TransientModel):
    _inherit = "mail.compose.message"

    helpdesk_send_target_stage_id = fields.Many2one(
        comodel_name="helpdesk.ticket.stage",
        compute="_compute_helpdesk_send_target_stage_id",
    )
    helpdesk_send_target_stage_name = fields.Char(
        related="helpdesk_send_target_stage_id.name",
    )
    helpdesk_change_stage = fields.Boolean()

    @api.depends("model", "res_ids", "composition_mode", "subtype_is_log")
    def _compute_helpdesk_send_target_stage_id(self):
        for wizard in self:
            stage = self.env["helpdesk.ticket.stage"]
            if (
                wizard.model == "helpdesk.ticket"
                and wizard.composition_mode == "comment"
                and not wizard.subtype_is_log
            ):
                res_ids = wizard._evaluate_res_ids()
                if len(res_ids) == 1:
                    ticket = self.env["helpdesk.ticket"].browse(res_ids)
                    stage = ticket.team_id.send_target_stage_id
            wizard.helpdesk_send_target_stage_id = stage

    def _action_send_mail(self, auto_commit=False):
        if any(self.mapped("helpdesk_change_stage")):
            self = self.with_context(helpdesk_send_change_stage=True)
        return super()._action_send_mail(auto_commit=auto_commit)
