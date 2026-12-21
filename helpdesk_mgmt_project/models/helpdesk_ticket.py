from odoo import api, fields, models
from odoo.exceptions import UserError


class HelpdeskTicket(models.Model):
    _inherit = "helpdesk.ticket"

    project_id = fields.Many2one(
        string="Project", comodel_name="project.project", tracking=True
    )
    task_id = fields.Many2one(
        string="Task",
        comodel_name="project.task",
        compute="_compute_task_id",
        readonly=False,
        store=True,
        tracking=True,
    )
    milestone_id = fields.Many2one(
        "project.milestone",
        store=True,
        tracking=True,
        readonly=False,
        compute="_compute_milestone_id",
    )

    @api.depends("task_id")
    def _compute_milestone_id(self):
        for record in self:
            if record.task_id:
                record.milestone_id = record.task_id.milestone_id

    @api.depends("project_id")
    def _compute_task_id(self):
        for record in self:
            if record.task_id.project_id != record.project_id:
                record.task_id = False

    def _prepare_task_values(self):
        self.ensure_one()
        vals = {
            "name": self.name,
            "description": self.description,
            "project_id": self.project_id.id,
            "partner_id": self.partner_id.id,
            "company_id": self.company_id.id,
        }
        if self.milestone_id:
            vals["milestone_id"] = self.milestone_id.id
        if self.user_id:
            vals["user_ids"] = [fields.Command.set(self.user_id.ids)]
        return vals

    def action_create_task(self):
        self.ensure_one()
        if not self.project_id:
            raise UserError(
                self.env._("Please select a project before creating a task.")
            )
        if self.task_id:
            raise UserError(self.env._("A task is already linked to this ticket."))
        task = self.env["project.task"].create(self._prepare_task_values())
        self.task_id = task
        return True
