# Copyright 2024 Hunki Enterprises BV
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl-3.0)

from odoo.fields import Command
from odoo.tests.common import TransactionCase


class TestHelpdeskMgmtProjectStage(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ticket_stage_progress = cls.env.ref(
            "helpdesk_mgmt.helpdesk_ticket_stage_in_progress"
        )
        cls.task_stage_progress = cls.env["project.task.type"].create(
            {
                "name": "stage in progress",
                "ticket_stage_ids": [Command.link(cls.ticket_stage_progress.id)],
            }
        )
        cls.ticket_stage_done = cls.env.ref("helpdesk_mgmt.helpdesk_ticket_stage_done")
        cls.task_stage_done = cls.env["project.task.type"].create(
            {
                "name": "stage done",
                "ticket_stage_ids": [Command.link(cls.ticket_stage_done.id)],
            }
        )
        cls.project = cls.env["project.project"].create(
            {
                "name": "Helpdesk project",
                "type_ids": [
                    Command.set((cls.task_stage_progress + cls.task_stage_done).ids)
                ],
            }
        )
        cls.task = cls.env["project.task"].create(
            {
                "name": "Ticket task",
                "project_id": cls.project.id,
                "stage_id": cls.task_stage_progress.id,
            }
        )
        cls.ticket = cls.env["helpdesk.ticket"].create(
            {
                "name": "Ticket",
                "project_id": cls.project.id,
                "description": "Change stage",
            }
        )
        cls.user = cls.env.ref("base.user_demo")

    def test_task_sync(self):
        """Test that configured stages stay in sync"""
        ticket = self.ticket.with_user(self.user)
        task = self.task.with_user(self.user)
        task.stage_id = self.task_stage_progress
        ticket.task_id = task
        task.stage_id = self.task_stage_done
        self.assertEqual(ticket.stage_id, self.ticket_stage_done)
        ticket.stage_id = self.ticket_stage_done
        self.assertEqual(task.stage_id, self.task_stage_done)
        ticket.stage_id = self.ticket_stage_progress
        self.assertEqual(task.stage_id, self.task_stage_progress)
        task.stage_id = False
        self.assertEqual(ticket.stage_id, self.ticket_stage_progress)

    def test_sync_limit_single_task_blocks_sibling_cascade(self):
        """A stage flagged "Sync Only If Single Task" must not propagate
        a stage change to a task that is shared by more than one ticket,
        nor let that task cascade the change back to its other tickets."""
        self.ticket_stage_done.sync_limit_single_task = True
        task = self.task.with_user(self.user)
        task.stage_id = self.task_stage_progress
        ticket_1 = self.ticket.with_user(self.user)
        ticket_1.task_id = task
        ticket_2 = (
            self.env["helpdesk.ticket"]
            .create(
                {
                    "name": "Ticket 2",
                    "project_id": self.project.id,
                    "description": "Second ticket on the same task",
                }
            )
            .with_user(self.user)
        )
        ticket_2.task_id = task
        ticket_2.stage_id = self.ticket_stage_progress

        # Moving one ticket to the limited stage must not move the
        # shared task (it has two tickets), nor the sibling ticket.
        ticket_1.stage_id = self.ticket_stage_done
        self.assertEqual(task.stage_id, self.task_stage_progress)
        self.assertEqual(ticket_2.stage_id, self.ticket_stage_progress)

        # Moving the task itself must not cascade to either ticket.
        task.stage_id = self.task_stage_done
        self.assertEqual(ticket_1.stage_id, self.ticket_stage_done)
        self.assertEqual(ticket_2.stage_id, self.ticket_stage_progress)

    def test_sync_limit_single_task_allows_single_ticket(self):
        """With the limit enabled, a task linked to a single ticket still
        syncs normally in both directions."""
        self.ticket_stage_done.sync_limit_single_task = True
        ticket = self.ticket.with_user(self.user)
        task = self.task.with_user(self.user)
        task.stage_id = self.task_stage_progress
        ticket.task_id = task

        task.stage_id = self.task_stage_done
        self.assertEqual(ticket.stage_id, self.ticket_stage_done)

        ticket.stage_id = self.ticket_stage_progress
        self.assertEqual(task.stage_id, self.task_stage_progress)
