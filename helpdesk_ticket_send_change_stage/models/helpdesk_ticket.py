# Copyright 2026 Nitrokey GmbH
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import models

from odoo.addons.mail.tools.discuss import Store


class HelpdeskTicket(models.Model):
    _inherit = "helpdesk.ticket"

    def _message_post_after_hook(self, message, msg_vals):
        res = super()._message_post_after_hook(message, msg_vals)
        if self.env.context.get("helpdesk_send_change_stage"):
            target = self.team_id.send_target_stage_id
            if (
                target
                and self.stage_id != target
                and message.subtype_id == self.env.ref("mail.mt_comment")
            ):
                self.with_context(helpdesk_send_change_stage=False).stage_id = target
        return res

    def _thread_to_store(self, store: Store, /, *, request_list=None, **kwargs):
        res = super()._thread_to_store(store, request_list=request_list, **kwargs)
        if request_list is not None:
            for ticket in self:
                stage = ticket.team_id.send_target_stage_id
                store.add(
                    ticket,
                    {
                        "helpdeskSendTargetStage": (
                            {"id": stage.id, "name": stage.name} if stage else False
                        ),
                    },
                    as_thread=True,
                )
        return res
