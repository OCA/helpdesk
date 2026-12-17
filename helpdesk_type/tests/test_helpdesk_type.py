from odoo.tests import Form, tagged

from odoo.addons.helpdesk_mgmt.tests import test_helpdesk_ticket
from odoo.addons.helpdesk_type.controllers.main import HelpdeskTicketControllerTypes
from odoo.addons.http_routing.tests.common import MockRequest


@tagged("post_install", "-at_install")
class TestHelpdeskType(test_helpdesk_ticket.TestHelpdeskTicket):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Ticket = cls.env["helpdesk.ticket"]
        Team = cls.env["helpdesk.ticket.team"].with_user(cls.manager)
        Type = cls.env["helpdesk.ticket.type"].with_user(cls.manager)

        cls.ht_team1 = Team.create({"name": "Team 1", "user_ids": [(4, cls.user.id)]})
        cls.ht_type1 = Type.create(
            {"name": "Type 1", "team_ids": [(4, cls.ht_team1.id)]}
        )
        cls.ht_type2 = Type.create({"name": "Type 2"})
        cls.ht_ticket1 = Ticket.create(
            {"name": "Test 1", "description": "Ticket test 1"}
        )

    def test_helpdesk_onchange_type_id(self):
        self.ht_ticket1.write({"team_id": self.ht_team1.id, "user_id": self.user.id})
        with Form(self.ht_ticket1) as ticket_form:
            ticket_form.type_id = self.ht_type1
        self.assertEqual(
            self.ht_ticket1.team_id,
            self.ht_team1,
            "Helpdesk Ticket: when type is changed, ticket team should be unchanged"
            " if current team belongs to the new type",
        )
        self.assertEqual(
            self.ht_ticket1.user_id,
            self.user,
            "Helpdesk Ticket: when type is changed, ticket user should be unchanged"
            " if user belongs to a that belongs to the new type",
        )
        with Form(self.ht_ticket1) as ticket_form:
            ticket_form.type_id = self.ht_type2
        self.assertFalse(
            self.ht_ticket1.team_id,
            "Helpdesk Ticket: When type is changed, ticket team should be reset if"
            " current team does not belong to the new type",
        )
        self.assertFalse(
            self.ht_ticket1.user_id,
            "Helpdesk Ticket: When type is changed, ticket user should be reset if"
            " current user does not belong to a team assigned to the new type",
        )

    def test_portal_type_selection(self):
        hidden = self.ht_type2.with_user(self.manager)
        hidden.show_in_portal = False
        company = self.env.company.sudo()
        company.helpdesk_mgmt_portal_type = False
        company.helpdesk_mgmt_portal_type_id_required = False
        controller = HelpdeskTicketControllerTypes()
        submit = {
            "subject": "Portal ticket",
            "description": "Created from the portal",
        }
        with MockRequest(self.env):
            values = controller._get_create_new_ticket_values()
            self.assertFalse(values["types"])
            self.assertFalse(values["ticket_type_id_required"])
            vals = controller._prepare_submit_ticket_vals(**submit)
            self.assertNotIn("type_id", vals)

            company.helpdesk_mgmt_portal_type = True
            company.helpdesk_mgmt_portal_type_id_required = True
            values = controller._get_create_new_ticket_values()
            self.assertIn(self.ht_type1, values["types"])
            self.assertNotIn(hidden, values["types"])
            self.assertTrue(values["ticket_type_id_required"])
            vals = controller._prepare_submit_ticket_vals(**submit)
            self.assertNotIn("type_id", vals)
            vals = controller._prepare_submit_ticket_vals(**submit, type="nope")
            self.assertNotIn("type_id", vals)
            vals = controller._prepare_submit_ticket_vals(**submit, type="999999")
            self.assertNotIn("type_id", vals)
            vals = controller._prepare_submit_ticket_vals(
                **submit, type=str(self.ht_type1.id)
            )
            self.assertEqual(vals["type_id"], self.ht_type1.id)
