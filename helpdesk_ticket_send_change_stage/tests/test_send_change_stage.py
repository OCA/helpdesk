# Copyright 2026 Nitrokey GmbH
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import Form, new_test_user

from odoo.addons.base.tests.common import BaseCommon
from odoo.addons.mail.tools.discuss import Store


class TestSendChangeStage(BaseCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user = new_test_user(
            cls.env,
            login="helpdesk_send_change_stage-user",
            groups="helpdesk_mgmt.group_helpdesk_user",
        )
        cls.stage_new = cls.env.ref("helpdesk_mgmt.helpdesk_ticket_stage_new")
        cls.stage_awaiting = cls.env.ref("helpdesk_mgmt.helpdesk_ticket_stage_awaiting")
        cls.team = cls.env["helpdesk.ticket.team"].create(
            {
                "name": "Team with target stage",
                "user_ids": [(6, 0, cls.user.ids)],
                "send_target_stage_id": cls.stage_awaiting.id,
            }
        )
        cls.team_no_target = cls.env["helpdesk.ticket.team"].create(
            {"name": "Team without target stage"}
        )
        cls.partner = cls.env["res.partner"].create(
            {"name": "Customer", "email": "customer@example.com"}
        )

    def _create_ticket(self, team):
        return (
            self.env["helpdesk.ticket"]
            .with_user(self.user)
            .create(
                {
                    "name": "Ticket",
                    "description": "Description",
                    "team_id": team.id,
                    "partner_id": self.partner.id,
                    "stage_id": self.stage_new.id,
                }
            )
        )

    def _post(self, ticket, change_stage=True, subtype_xmlid="mail.mt_comment"):
        ticket.with_context(helpdesk_send_change_stage=change_stage).message_post(
            body="Hello", message_type="comment", subtype_xmlid=subtype_xmlid
        )

    def test_message_post_with_flag_changes_stage(self):
        ticket = self._create_ticket(self.team)
        self._post(ticket)
        self.assertEqual(ticket.stage_id, self.stage_awaiting)

    def test_message_post_without_flag_keeps_stage(self):
        ticket = self._create_ticket(self.team)
        self._post(ticket, change_stage=False)
        self.assertEqual(ticket.stage_id, self.stage_new)

    def test_note_keeps_stage(self):
        ticket = self._create_ticket(self.team)
        self._post(ticket, subtype_xmlid="mail.mt_note")
        self.assertEqual(ticket.stage_id, self.stage_new)

    def test_team_without_target_keeps_stage(self):
        ticket = self._create_ticket(self.team_no_target)
        self._post(ticket)
        self.assertEqual(ticket.stage_id, self.stage_new)

    def _composer_form(self, ticket, subtype_xmlid="mail.mt_comment"):
        return Form(
            self.env["mail.compose.message"]
            .with_user(self.user)
            .with_context(
                default_model="helpdesk.ticket",
                default_res_ids=ticket.ids,
                default_composition_mode="comment",
                default_subtype_xmlid=subtype_xmlid,
            )
        )

    def test_composer_target_stage(self):
        ticket = self._create_ticket(self.team)
        composer = self._composer_form(ticket)
        self.assertEqual(composer.helpdesk_send_target_stage_id, self.stage_awaiting)
        note = self._composer_form(ticket, subtype_xmlid="mail.mt_note")
        self.assertFalse(note.helpdesk_send_target_stage_id)
        other = self._composer_form(self._create_ticket(self.team_no_target))
        self.assertFalse(other.helpdesk_send_target_stage_id)

    def test_composer_send_and_change_stage(self):
        ticket = self._create_ticket(self.team)
        composer = self._composer_form(ticket)
        composer.body = "Hello"
        wizard = composer.save()
        wizard.helpdesk_change_stage = True
        wizard.action_send_mail()
        self.assertEqual(ticket.stage_id, self.stage_awaiting)
        self.assertEqual(
            ticket.message_ids[:1].subtype_id, self.env.ref("mail.mt_comment")
        )

    def test_composer_plain_send_keeps_stage(self):
        ticket = self._create_ticket(self.team)
        composer = self._composer_form(ticket)
        composer.body = "Hello"
        composer.save().action_send_mail()
        self.assertEqual(ticket.stage_id, self.stage_new)

    def _thread_store_values(self, ticket):
        store = Store()
        ticket._thread_to_store(store, request_list=[])
        return next(
            vals
            for vals in store.get_result()["mail.thread"]
            if vals["model"] == "helpdesk.ticket" and vals["id"] == ticket.id
        )

    def test_thread_to_store(self):
        values = self._thread_store_values(self._create_ticket(self.team))
        self.assertEqual(
            values["helpdeskSendTargetStage"],
            {"id": self.stage_awaiting.id, "name": self.stage_awaiting.name},
        )
        values = self._thread_store_values(self._create_ticket(self.team_no_target))
        self.assertIs(values["helpdeskSendTargetStage"], False)
