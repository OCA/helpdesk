from unittest.mock import patch

from odoo.tools.safe_eval import safe_eval

from odoo.addons.helpdesk_mgmt.tests.common import TestHelpdeskTicketBase


class TestHelpdeskTicketProject(TestHelpdeskTicketBase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        Ticket = cls.env["helpdesk.ticket"]
        Project = cls.env["project.project"]
        Task = cls.env["project.task"]
        cls.ticket = cls.ticket_a_unassigned
        cls.ticket2 = Ticket.create({"name": "Test 2", "description": "Ticket test2"})
        cls.project1 = Project.create({"name": "Test Helpdesk-Project 1"})
        cls.milestone = cls.env["project.milestone"].create(
            {"name": "My milestone", "project_id": cls.project1.id}
        )
        cls.task_project1 = Task.create(
            {"name": "Test Task Helpdesk-Project 1", "project_id": cls.project1.id}
        )
        cls.project2 = Project.create({"name": "Test Helpdesk-Project 2"})
        cls.task_project2 = Task.create(
            {"name": "Test Task Helpdesk-Project 2", "project_id": cls.project2.id}
        )
        cls.ticket.write(
            {"project_id": cls.project1.id, "task_id": cls.task_project1.id}
        )
        cls.ticket2.write(
            {"project_id": cls.project1.id, "task_id": cls.task_project1.id}
        )

    def _create_task_with_ticket(self, closed=False):
        """Create a task that has exactly one ticket (optionally closed)."""
        task = self.env["project.task"].create(
            {"name": "Single Ticket Task", "project_id": self.project1.id}
        )
        ticket = self.env["helpdesk.ticket"].create(
            {
                "name": "Single ticket",
                "description": "Single ticket",
                "project_id": self.project1.id,
                "task_id": task.id,
            }
        )
        if closed:
            ticket.write({"stage_id": self.stage_closed.id})
        return task, ticket

    def _get_base_action(self):
        return self.env["ir.actions.act_window"]._for_xml_id(
            "helpdesk_mgmt.action_helpdesk_ticket_kanban_from_dashboard"
        )

    def test_helpdesk_ticket_project_task(self):
        self.ticket.write({"project_id": self.project2.id})
        self.assertFalse(
            self.ticket.task_id,
            "Helpdesk Ticket: When change the project "
            "the ticket task should be reset.",
        )

    def test_helpdesk_ticket_counts(self):
        self.assertEqual(
            self.project1.ticket_count,
            2,
            "Helpdesk Ticket: Project should have two related tickets.",
        )
        self.assertEqual(
            self.project1.todo_ticket_count,
            2,
            "Helpdesk Ticket: Project should have two related todo tickets.",
        )
        self.assertEqual(
            self.task_project1.ticket_count,
            2,
            "Helpdesk Ticket: Task have two realted tickets.",
        )
        self.assertEqual(
            self.task_project1.todo_ticket_count,
            2,
            "Helpdesk Ticket: Task have two realted tickets.",
        )
        self.assertEqual(
            self.project2.ticket_count,
            0,
            "Helpdesk Ticket: Project should have two related tickets.",
        )
        self.assertEqual(
            self.task_project2.ticket_count,
            0,
            "Helpdesk Ticket: Task have two realted tickets.",
        )
        self.ticket.write({"stage_id": self.stage_closed.id})
        self.assertEqual(
            self.project1.ticket_count,
            2,
            "Helpdesk Ticket: Project should have two related tickets.",
        )
        self.assertEqual(
            self.project1.todo_ticket_count,
            1,
            "Helpdesk Ticket: Project should have one related todo tickets.",
        )
        self.assertEqual(
            self.task_project1.todo_ticket_count,
            1,
            "Helpdesk Ticket: Task have one realted tickets.",
        )

    def test_compute_ticket_count(self):
        """Test computation of ticket_count and todo_ticket_count on tasks"""
        self.assertEqual(self.task_project1.ticket_count, 2)
        self.assertEqual(self.task_project1.todo_ticket_count, 2)

        # Close one ticket and check counts again
        self.ticket.write({"stage_id": self.stage_closed.id})
        self.assertEqual(self.task_project1.ticket_count, 2)
        self.assertEqual(self.task_project1.todo_ticket_count, 1)

    def test_action_view_ticket(self):
        """Test action_view_ticket for correct domain and view modes"""
        action = self.task_project1.action_view_ticket()
        self.assertEqual(action["domain"], [("task_id", "=", self.task_project1.id)])
        # If only one ticket, should open in form view
        single_ticket_task = self.env["project.task"].create(
            {"name": "Single Ticket Task", "project_id": self.project1.id}
        )
        self.ticket.write({"task_id": single_ticket_task.id})
        action = single_ticket_task.action_view_ticket()
        self.assertEqual(action["res_id"], self.ticket.id)

    def test_action_view_ticket_no_tickets(self):
        """A task without tickets opens the list view, filtered on the task."""
        task = self.env["project.task"].create(
            {"name": "Task without tickets", "project_id": self.project1.id}
        )
        self.assertFalse(task.ticket_ids)
        action = task.action_view_ticket()
        self.assertEqual(action["domain"], [("task_id", "=", task.id)])
        self.assertFalse(action.get("res_id"))
        view_types = [view_type for _view_id, view_type in action["views"]]
        self.assertEqual(view_types[0], "list")
        self.assertEqual(view_types.count("list"), 1)
        tree = self.env.ref("helpdesk_mgmt.ticket_view_tree", False)
        self.assertEqual(action["views"][0], (tree and tree.id or False, "list"))

    def test_action_view_ticket_multiple_tickets(self):
        """A task with several tickets opens the list view first."""
        self.assertEqual(self.task_project1.ticket_count, 2)
        action = self.task_project1.action_view_ticket()
        self.assertEqual(action["domain"], [("task_id", "=", self.task_project1.id)])
        self.assertFalse(action.get("res_id"))
        view_types = [view_type for _view_id, view_type in action["views"]]
        self.assertEqual(view_types[0], "list")
        self.assertEqual(view_types.count("list"), 1)

    def test_action_view_ticket_single_open_ticket(self):
        """A task with a single open ticket opens it directly in form view."""
        task, ticket = self._create_task_with_ticket()
        self.assertEqual(task.ticket_count, 1)
        self.assertFalse(ticket.closed)
        action = task.action_view_ticket()
        self.assertEqual(action["domain"], [("task_id", "=", task.id)])
        self.assertEqual(action["res_id"], ticket.id)
        view_types = [view_type for _view_id, view_type in action["views"]]
        self.assertEqual(view_types[0], "form")
        self.assertEqual(view_types.count("form"), 1)
        form = self.env.ref("helpdesk_mgmt.ticket_view_form", False)
        self.assertEqual(action["views"][0], (form and form.id or False, "form"))

    def test_action_view_ticket_single_closed_ticket(self):
        """A task whose only ticket is closed keeps the default action views
        (no direct jump to the form, no res_id)."""
        task, ticket = self._create_task_with_ticket(closed=True)
        self.assertEqual(task.ticket_count, 1)
        self.assertTrue(ticket.closed)
        action = task.action_view_ticket()
        self.assertEqual(action["domain"], [("task_id", "=", task.id)])
        self.assertFalse(action.get("res_id"))
        self.assertEqual(action["views"], self._get_base_action()["views"])

    def test_action_view_ticket_single_open_ticket_without_views(self):
        """If the base action defines no ``views`` the form view is used alone."""

        def _action_without_views(self_, full_xml_id):
            return {
                "type": "ir.actions.act_window",
                "res_model": "helpdesk.ticket",
            }

        task, ticket = self._create_task_with_ticket()
        act_window_class = type(self.env["ir.actions.act_window"])
        with patch.object(act_window_class, "_for_xml_id", _action_without_views):
            action = task.action_view_ticket()
        form = self.env.ref("helpdesk_mgmt.ticket_view_form", False)
        self.assertEqual(action["views"], [(form and form.id or False, "form")])
        self.assertEqual(action["res_id"], ticket.id)
        self.assertEqual(action["domain"], [("task_id", "=", task.id)])

    def test_project_update_buttons(self):
        """Test that the project update button is only visible to users with the
        'Project / Project Manager' group.
        """
        user = self._create_new_internal_user(groups="project.group_project_user")

        buttons = self.project1.with_user(user)._get_stat_buttons()
        self.assertFalse(
            any(
                button["action"] == "action_open_helpdesk_tickets" for button in buttons
            )
        )
        buttons = self.project1._get_stat_buttons()
        self.assertTrue(
            any(
                button["action"] == "action_open_helpdesk_tickets" for button in buttons
            )
        )
        action = self.project1.action_open_helpdesk_tickets()
        tickets = self.env[action["res_model"]].search(action["domain"])
        self.assertEqual(len(tickets), 2)
        self.assertIn(self.ticket, tickets)
        self.assertIn(self.ticket2, tickets)

    def test_milestones(self):
        ticket_1 = self.env["helpdesk.ticket"].create(
            {
                "name": "Test ticket 01",
                "description": "Test Ticket",
                "project_id": self.project1.id,
            }
        )
        self.assertFalse(ticket_1.milestone_id)
        self.assertEqual(0, self.milestone.helpdesk_ticket_count)
        task = self.env["project.task"].create(
            {
                "name": "My test task",
                "project_id": self.project1.id,
                "milestone_id": self.milestone.id,
            }
        )
        ticket_1.task_id = task
        self.assertEqual(ticket_1.milestone_id, self.milestone)
        self.assertEqual(1, self.milestone.helpdesk_ticket_count)
        action = self.milestone.action_view_helpdesk_ticket()
        self.assertIn("res_id", action)
        self.assertEqual(action["res_id"], ticket_1.id)
        ticket_2 = self.env["helpdesk.ticket"].create(
            {
                "name": "Test ticket 02",
                "description": "Test Ticket",
                "project_id": self.project1.id,
                "milestone_id": self.milestone.id,
            }
        )
        self.milestone.invalidate_recordset()
        self.assertEqual(2, self.milestone.helpdesk_ticket_count)
        action = self.milestone.action_view_helpdesk_ticket()
        self.assertFalse(action.get("res_id"))
        milestone_requests = self.env[action["res_model"]].search(
            safe_eval(action["domain"], locals_dict={"active_id": self.milestone.id})
        )
        self.assertEqual(2, len(milestone_requests))
        self.assertIn(ticket_1, milestone_requests)
        self.assertIn(ticket_2, milestone_requests)
