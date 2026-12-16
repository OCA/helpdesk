# Copyright 2025 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from lxml import etree

from odoo import Command
from odoo.tests.common import TransactionCase, new_test_user


class TestFSMEquipment(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Create test data
        cls.location = cls.env["fsm.location"].create(
            {
                "name": "Equipment Test Location",
                "owner_id": cls.env.company.partner_id.id,
            }
        )
        cls.equipment = cls.env["fsm.equipment"].create(
            {
                "name": "Test Equipment",
                "location_id": cls.location.id,
            }
        )

    def test_01_helpdesk_ticket_count_computation(self):
        """Test that helpdesk ticket count is computed correctly"""
        # Initially no tickets
        self.assertEqual(self.equipment.helpdesk_ticket_count, 0)

        # Create tickets and verify count
        ticket1 = self.env["helpdesk.ticket"].create(
            {
                "name": "Ticket 1",
                "equipment_id": self.equipment.id,
                "description": "Ticket test",
                "fsm_location_id": self.location.id,
            }
        )
        self.assertEqual(self.equipment.helpdesk_ticket_count, 1)

        self.env["helpdesk.ticket"].create(
            {
                "name": "Ticket 2",
                "equipment_id": self.equipment.id,
                "description": "Ticket test",
                "fsm_location_id": self.location.id,
            }
        )
        self.assertEqual(self.equipment.helpdesk_ticket_count, 2)

        ticket1.active = False
        self.assertEqual(self.equipment.helpdesk_ticket_count, 1)
        ticket1.active = True
        self.assertEqual(self.equipment.helpdesk_ticket_count, 2)

        # Remove a ticket and verify count
        ticket1.unlink()
        self.assertEqual(self.equipment.helpdesk_ticket_count, 1)

    def test_02_action_view_helpdesk_tickets(self):
        ticket = self.env["helpdesk.ticket"].create(
            {
                "name": "Ticket",
                "equipment_id": self.equipment.id,
                "description": "Ticket test",
                "fsm_location_id": self.location.id,
            }
        )
        action = self.equipment.action_view_helpdesk_tickets()
        self.assertFalse(action["id"])
        self.assertFalse(action["path"])
        self.assertEqual(self.env["helpdesk.ticket"].search(action["domain"]), ticket)
        self.assertEqual(action["context"]["default_equipment_id"], self.equipment.id)
        self.assertEqual(action["context"]["default_fsm_location_id"], self.location.id)

    def test_normal_user_count_and_action_respect_ticket_access(self):
        user = new_test_user(
            self.env,
            login="equipment_helpdesk_user",
            groups="base.group_user,helpdesk_mgmt.group_helpdesk_user_own,"
            "fieldservice.group_fsm_user_own",
        )
        self.assertFalse(user.has_group("helpdesk_mgmt.group_helpdesk_manager"))
        self.assertFalse(user.has_group("fieldservice.group_fsm_manager"))
        tickets = self.env["helpdesk.ticket"].create(
            [
                {
                    "name": name,
                    "description": "Equipment access check",
                    "equipment_id": self.equipment.id,
                    "fsm_location_id": self.location.id,
                    "user_id": owner.id,
                }
                for name, owner in [
                    ("Own ticket", user),
                    ("Other ticket", self.env.user),
                ]
            ]
        )
        equipment = self.equipment.with_user(user)
        # A privileged read must not populate the restricted user's count.
        self.assertEqual(equipment.sudo().helpdesk_ticket_count, 2)
        self.assertEqual(equipment.helpdesk_ticket_count, 1)
        self.assertEqual(equipment.sudo().helpdesk_ticket_count, 2)
        action = equipment.action_view_helpdesk_tickets()
        visible = self.env["helpdesk.ticket"].with_user(user).search(action["domain"])
        self.assertEqual(visible, tickets[0])

    def test_ticket_count_respects_enabled_companies(self):
        company = self.env.company
        other = self.env["res.company"].create({"name": "Other ticket company"})
        user = new_test_user(
            self.env,
            login="equipment_multicompany_user",
            groups="helpdesk_mgmt.group_helpdesk_user,fieldservice.group_fsm_user_own",
        )
        user.company_ids = [Command.link(other.id)]
        self.env["helpdesk.ticket"].create(
            [
                {
                    "name": "Equipment ticket",
                    "description": "Company access check",
                    "equipment_id": self.equipment.id,
                    "fsm_location_id": self.location.id,
                    "company_id": current.id,
                }
                for current in (company, other)
            ]
        )
        equipment = self.equipment.with_user(user)
        both = equipment.with_context(allowed_company_ids=[company.id, other.id])
        single = equipment.with_context(allowed_company_ids=[company.id])
        self.assertEqual(both.helpdesk_ticket_count, 2)
        self.assertEqual(single.helpdesk_ticket_count, 1)
        self.assertEqual(both.helpdesk_ticket_count, 2)

    def test_equipment_form_contains_tickets_button(self):
        view = self.env["fsm.equipment"].get_view(
            self.env.ref("fieldservice.fsm_equipment_form_view").id, "form"
        )
        arch = etree.fromstring(view["arch"])
        buttons = arch.xpath(
            "//div[@name='button_box']/button[@name='action_view_helpdesk_tickets']"
        )
        self.assertEqual(len(buttons), 1)
        self.assertTrue(buttons[0].xpath("field[@name='helpdesk_ticket_count']"))
