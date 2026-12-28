from datetime import timedelta

from odoo import fields
from odoo.tests.common import TransactionCase


class TestHelpdeskTicketTokenExpiry(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner_model = cls.env["res.partner"]
        cls.ticket_model = cls.env["helpdesk.ticket"]
        cls.config_parameter = cls.env["ir.config_parameter"].sudo()

        cls.config_parameter.set_param(
            "helpdesk_ticket_token_expiry.expiration_days", "10"
        )

    def _assert_expiration(self, ticket, days=10):
        now = fields.Datetime.now()
        self.assertTrue(ticket.token_expiration)
        self.assertGreaterEqual(
            ticket.token_expiration,
            now + timedelta(days=days) - timedelta(seconds=5),
        )
        self.assertLessEqual(
            ticket.token_expiration,
            now + timedelta(days=days) + timedelta(seconds=5),
        )

    def test_anonymous_partner_ticket_expires(self):
        partner = self.partner_model.create(
            {
                "name": "Anonymous sender",
                "email": "anonymous@example.com",
            }
        )

        ticket = self.ticket_model.create(
            {
                "name": "Anonymous ticket",
                "description": "Anonymous ticket description",
                "partner_id": partner.id,
            }
        )

        self._assert_expiration(ticket)

    def test_incoming_ticket_without_author_expires(self):
        ticket = self.ticket_model.message_new(
            {
                "subject": "Ticket without author",
                "body": "Ticket description",
                "email_from": "unknown@example.com",
                "author_id": False,
            }
        )

        self._assert_expiration(ticket)

    def test_portal_user_ticket_does_not_expire(self):
        partner = self.partner_model.create(
            {
                "name": "Portal sender",
                "email": "portal@example.com",
            }
        )

        self.env["res.users"].with_context(no_reset_password=True).create(
            {
                "name": "Portal sender",
                "login": "portal@example.com",
                "partner_id": partner.id,
                "groups_id": [(6, 0, [self.env.ref("base.group_portal").id])],
            }
        )

        ticket = self.ticket_model.create(
            {
                "name": "Portal user ticket",
                "description": "Portal ticket description",
                "partner_id": partner.id,
            }
        )

        self.assertFalse(ticket.token_expiration)
        ticket._portal_ensure_token()
        self.assertFalse(ticket.token_expiration)

    def test_invalid_expiration_parameter_uses_default(self):
        self.config_parameter.set_param(
            "helpdesk_ticket_token_expiry.expiration_days", "invalid"
        )

        self.assertEqual(self.ticket_model._get_token_expiration_days(), 30)

    def test_zero_expiration_days(self):
        self.config_parameter.set_param(
            "helpdesk_ticket_token_expiry.expiration_days", "0"
        )

        self.assertEqual(self.ticket_model._get_token_expiration_days(), 0)
