# Copyright 2026 Nitrokey GmbH
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models


class HelpdeskTicketTeam(models.Model):
    _inherit = "helpdesk.ticket.team"

    send_target_stage_id = fields.Many2one(
        comodel_name="helpdesk.ticket.stage",
        string="Stage After Sending",
        domain="['|', ('team_ids', '=', False), ('team_ids', 'in', id)]",
        help="Adds a 'Send & Change to <stage>' button to the message composer "
        "of tickets of this team, which moves the ticket to this stage after "
        "the message is sent.",
    )
