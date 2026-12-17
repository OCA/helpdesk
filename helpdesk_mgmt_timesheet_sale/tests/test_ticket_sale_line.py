# Copyright 2026 Tiago Chaves
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged("post_install", "-at_install")
class TestTicketSaleLine(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Ticket customer"})
        cls.other = cls.env["res.partner"].create({"name": "Other customer"})
        cls.product = cls.env["product.product"].create(
            {
                "name": "Billable service",
                "type": "service",
                "invoice_policy": "order",
                "list_price": 50,
            }
        )
        cls.order = cls.env["sale.order"].create({"partner_id": cls.partner.id})
        cls.sale_line = cls.env["sale.order.line"].create(
            {
                "order_id": cls.order.id,
                "product_id": cls.product.id,
                "product_uom_qty": 1,
            }
        )
        cls.project = cls.env["project.project"].create(
            {
                "name": "Billable project",
                "partner_id": cls.partner.id,
                "allow_billable": True,
                "allow_timesheets": True,
                "sale_line_id": cls.sale_line.id,
            }
        )
        cls.employee = cls.env["hr.employee"].create({"name": "Timesheet worker"})

    def _ticket(self, **values):
        data = {
            "name": "Ticket",
            "description": "Ticket description",
            "partner_id": self.partner.id,
        }
        data.update(values)
        return self.env["helpdesk.ticket"].create(data)

    def test_domain_and_non_billable_ticket(self):
        self.assertTrue(self.env["helpdesk.ticket"]._domain_sale_line_id())
        ticket = self._ticket()
        self.assertFalse(ticket.sale_line_id)
        self.assertFalse(ticket.sale_order_id)

    def test_sale_line_comes_from_the_task_when_partners_match(self):
        task = self.env["project.task"].create(
            {
                "name": "Task",
                "project_id": self.project.id,
                "partner_id": self.partner.id,
                "sale_line_id": self.sale_line.id,
            }
        )
        ticket = self._ticket(project_id=self.project.id, task_id=task.id)
        self.assertEqual(ticket.sale_line_id, self.sale_line)
        self.assertEqual(ticket.sale_order_id, self.order)

    def test_sale_line_falls_back_to_the_milestone(self):
        milestone = self.env["project.milestone"].create(
            {
                "name": "Milestone",
                "project_id": self.project.id,
                "sale_line_id": self.sale_line.id,
            }
        )
        task = self.env["project.task"].create(
            {
                "name": "Task",
                "project_id": self.project.id,
                "partner_id": self.other.id,
                "sale_line_id": self.sale_line.id,
                "milestone_id": milestone.id,
            }
        )
        ticket = self._ticket(
            project_id=self.project.id,
            task_id=task.id,
            milestone_id=milestone.id,
        )
        self.assertEqual(ticket.sale_line_id, self.sale_line)

    def test_sale_line_falls_back_to_the_project(self):
        self.project.sale_line_id = self.sale_line
        ticket = self._ticket(project_id=self.project.id)
        self.assertEqual(ticket.sale_line_id, self.sale_line)
        self.assertEqual(ticket.sale_order_id, self.order)

    def test_sale_order_is_cleared_for_a_different_partner(self):
        ticket = self._ticket(project_id=self.project.id, partner_id=self.other.id)
        self.assertFalse(ticket.sale_line_id)
        self.assertFalse(ticket.sale_order_id)

    def test_sale_order_fills_an_empty_partner(self):
        ticket = self._ticket(project_id=self.project.id, partner_id=False)
        self.assertEqual(ticket.partner_id, self.partner)
        self.assertEqual(ticket.sale_order_id, self.order)

    def test_sale_order_fills_an_empty_partner_when_project_changes(self):
        ticket = self._ticket(partner_id=False)
        self.assertFalse(ticket.partner_id)
        ticket.write({"project_id": self.project.id})
        self.assertEqual(ticket.partner_id, self.partner)
        self.assertEqual(ticket.sale_order_id, self.order)

    def test_timesheet_uses_the_ticket_sale_line(self):
        ticket = self._ticket(project_id=self.project.id)
        values = {
            "name": "Time",
            "project_id": self.project.id,
            "employee_id": self.employee.id,
            "unit_amount": 1.0,
        }
        linked = self.env["account.analytic.line"].create(
            {**values, "ticket_id": ticket.id}
        )
        self.assertEqual(linked._timesheet_determine_sale_line(), ticket.sale_line_id)
        other = self.env["account.analytic.line"].create(values)
        other._timesheet_determine_sale_line()
