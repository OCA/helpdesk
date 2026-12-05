from odoo import api, fields, models, tools
from odoo.exceptions import AccessError


class HelpdeskTicket(models.Model):
    _name = "helpdesk.ticket"
    _description = "Helpdesk Ticket"
    _rec_name = "number"
    _rec_names_search = ["number", "name"]
    _order = "priority desc, sequence, number desc, id desc"
    _mail_post_access = "read"
    _inherit = [
        "mail.activity.mixin",
        "portal.mixin",
        "mail.tracking.duration.mixin",
    ]
    _track_duration_field = "stage_id"
    _primary_email = "partner_email"

    @api.depends("team_id")
    def _compute_stage_id(self):
        # This compute is executed on user change, even if not changing team, so let's
        # apply a preventive check for not changing stage if the current one is still
        # applicable to the current team
        for ticket in self:
            applicable_stages = ticket.team_id._get_applicable_stages()
            if ticket.stage_id not in applicable_stages:
                ticket.stage_id = applicable_stages[:1]

    @api.depends("team_id")
    def _compute_user_id(self):
        for ticket in self:
            if ticket.team_id and ticket.user_id not in ticket.team_id.user_ids:
                # If the user is not part of the team, we remove the user
                ticket.user_id = False

    @api.depends("user_id")
    def _compute_team_id(self):
        for ticket in self:
            if not ticket.team_id and ticket.user_id.helpdesk_team_ids:
                # If no team is set, we default to the user's first team
                ticket.team_id = ticket.user_id.helpdesk_team_ids[0]

    @api.model
    def _read_group_stage_ids(self, stages, domain):
        """Show always the stages without team, or stages of the default team."""
        search_domain = [
            "|",
            ("id", "in", stages.ids),
            ("team_ids", "=", False),
        ]
        default_team_id = self.default_get(["team_id"])
        if default_team_id:
            search_domain = [
                "|",
                ("team_ids", "=", default_team_id["team_id"]),
            ] + search_domain
        return stages.search(search_domain)

    @api.depends("duplicate_ids")
    def _compute_duplicate_count(self):
        for record in self:
            record.duplicate_count = len(record.duplicate_ids)

    number = fields.Char(string="Ticket number", default="/", readonly=True)
    name = fields.Char(string="Title", required=True)
    description = fields.Html(required=True, sanitize_style=True)
    notes = fields.Html(string="Internal notes")
    user_id = fields.Many2one(
        comodel_name="res.users",
        string="Assigned user",
        tracking=True,
        index=True,
        compute="_compute_user_id",
        store=True,
        readonly=False,
        domain="team_id and [('share', '=', False),('id', 'in', user_ids)] or [('share', '=', False)]",  # noqa E501,
    )
    user_ids = fields.Many2many(
        comodel_name="res.users", related="team_id.user_ids", string="Users"
    )
    stage_id = fields.Many2one(
        comodel_name="helpdesk.ticket.stage",
        compute="_compute_stage_id",
        store=True,
        readonly=False,
        ondelete="restrict",
        tracking=True,
        group_expand="_read_group_stage_ids",
        copy=False,
        index=True,
        domain="['|',('team_ids', '=', team_id),('team_ids','=',False)]",
    )
    partner_id = fields.Many2one(
        comodel_name="res.partner", string="Contact", check_company=True
    )
    commercial_partner_id = fields.Many2one(
        string="Commercial Partner",
        store=True,
        related="partner_id.commercial_partner_id",
    )
    partner_name = fields.Char(
        compute="_compute_partner_name", store=True, readonly=False
    )
    partner_email = fields.Char(
        string="Email", compute="_compute_partner_email", store=True, readonly=False
    )
    email_cc = fields.Char(string="Email cc")
    last_stage_update = fields.Datetime(default=fields.Datetime.now)
    assigned_date = fields.Datetime(copy=False)
    closed_date = fields.Datetime(copy=False)
    closed = fields.Boolean(related="stage_id.closed")
    unattended = fields.Boolean(related="stage_id.unattended", store=True)
    tag_ids = fields.Many2many(
        comodel_name="helpdesk.ticket.tag", string="Tags", ondelete="restrict"
    )
    company_id = fields.Many2one(
        comodel_name="res.company",
        required=True,
        default=lambda self: self.env.company,
    )
    channel_id = fields.Many2one(
        comodel_name="helpdesk.ticket.channel",
        help="Channel indicates where the source of a ticket"
        "comes from (it could be a phone call, an email...)",
    )
    category_id = fields.Many2one(
        comodel_name="helpdesk.ticket.category",
    )
    team_id = fields.Many2one(
        comodel_name="helpdesk.ticket.team",
        index=True,
        compute="_compute_team_id",
        store=True,
        readonly=False,
    )
    priority = fields.Selection(
        selection=[
            ("0", "Low"),
            ("1", "Medium"),
            ("2", "High"),
            ("3", "Very High"),
        ],
        default="1",
    )
    attachment_ids = fields.One2many(
        comodel_name="ir.attachment",
        inverse_name="res_id",
        domain=[("res_model", "=", "helpdesk.ticket")],
        string="Media Attachments",
    )
    color = fields.Integer(string="Color Index")
    kanban_state = fields.Selection(
        selection=[
            ("normal", "Default"),
            ("done", "Ready for next stage"),
            ("blocked", "Blocked"),
        ],
    )
    sequence = fields.Integer(
        index=True,
        default=10,
        help="Gives the sequence order when displaying a list of tickets.",
    )
    active = fields.Boolean(default=True)
    properties = fields.Properties(
        definition="team_id.ticket_properties", copy=True, precompute=False
    )

    duplicate_id = fields.Many2one(
        "helpdesk.ticket", string="Duplicate of", tracking=True, copy=False
    )
    duplicate_ids = fields.One2many(
        "helpdesk.ticket", "duplicate_id", string="Duplicate tickets"
    )
    duplicate_count = fields.Integer(compute="_compute_duplicate_count")
    duplicate_tracking_enabled = fields.Boolean(
        related="company_id.helpdesk_mgmt_duplicate_tracking"
    )

    def action_open_duplicate_wizard(self):
        self.ensure_one()
        target_stage = self.env.company.helpdesk_mgmt_duplicate_ticket_stage_id
        return {
            "name": "Mark as Duplicate",
            "type": "ir.actions.act_window",
            "res_model": "helpdesk.ticket.duplicate.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_ticket_id": self.id,
                "default_target_stage_id": target_stage.id,
            },
        }

    def action_view_duplicates(self):
        self.ensure_one()
        return {
            "name": "Duplicates",
            "type": "ir.actions.act_window",
            "res_model": "helpdesk.ticket",
            "view_mode": "list",
            "target": "new",
            "domain": [("duplicate_id", "=", self.id)],
        }

    @api.model
    def default_get(self, fields):
        # The appropriate user is defined only if the "Auto assign User" option is
        # checked in the company.
        # If the team is set, the user must belong to that team.
        defaults = super().default_get(fields)
        company_id = defaults.get("company_id") or self.env.company.id
        if "user_id" in fields and not defaults.get("user_id"):
            company = self.env["res.company"].browse(company_id)
            if company.helpdesk_mgmt_ticket_auto_assign:
                if defaults.get("team_id"):
                    team = self.env["helpdesk.ticket.team"].browse(
                        defaults.get("team_id")
                    )
                    if self.env.user in team.user_ids:
                        defaults["user_id"] = self.env.user.id
                else:
                    defaults["user_id"] = self.env.user.id
        return defaults

    @api.depends("name")
    def _compute_display_name(self):
        for ticket in self:
            ticket.display_name = f"{ticket.number} - {ticket.name}"

    def assign_to_me(self):
        self.ensure_one()
        if self.team_id and self.env.user not in self.team_id.user_ids:
            raise AccessError(
                self.env._(
                    "You cannot assign this ticket to yourself because you are not "
                    "a member of the assigned team."
                )
            )
        self.write({"user_id": self.env.user.id})

    @api.onchange("partner_id")
    def _onchange_partner_id(self):
        if self.partner_id:
            self.partner_name = self.partner_id.name
            self.partner_email = self.partner_id.email

    @api.depends("partner_id")
    def _compute_partner_name(self):
        for ticket in self:
            if ticket.partner_id and ticket.partner_id.name:
                ticket.partner_name = ticket.partner_id.name
            else:
                ticket.partner_name = ""

    @api.depends("partner_id")
    def _compute_partner_email(self):
        for ticket in self:
            if ticket.partner_id and ticket.partner_id.email:
                ticket.partner_email = ticket.partner_id.email
            else:
                ticket.partner_email = ""

    # ---------------------------------------------------
    # CRUD
    # ---------------------------------------------------

    def _creation_subtype(self):
        return self.env.ref("helpdesk_mgmt.hlp_tck_created")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("number", "/") == "/":
                vals["number"] = self._prepare_ticket_number(vals)
            if vals.get("user_id") and not vals.get("assigned_date"):
                vals["assigned_date"] = fields.Datetime.now()
            if not vals.get("team_id") and vals.get("category_id"):
                team_id = self._prepare_team_id(vals)
                if team_id:
                    vals["team_id"] = team_id
            if vals.get("team_id"):
                team = self.env["helpdesk.ticket.team"].browse([vals["team_id"]])
                if team.company_id:
                    vals["company_id"] = team.company_id.id
                if "stage_id" not in vals:
                    # Ensure that stage_id is set before creating the ticket
                    # so that the field is tracked correctly
                    # and notifications can be sent by email
                    # if a mail template is configured
                    vals["stage_id"] = team._get_applicable_stages()[:1].id
            # Automatically set default e-mail channel when created from the
            # fetchmail cron task
            if self.env.context.get("fetchmail_cron_running") and not vals.get(
                "channel_id"
            ):
                channel_email_id = self.env.ref(
                    "helpdesk_mgmt.helpdesk_ticket_channel_email",
                    raise_if_not_found=False,
                )
                if channel_email_id:
                    vals["channel_id"] = channel_email_id.id
        return super().create(vals_list)

    def copy(self, default=None):
        self.ensure_one()
        if default is None:
            default = {}
        if "number" not in default:
            default["number"] = self._prepare_ticket_number(default)
        res = super().copy(default)
        return res

    def write(self, vals):
        for _ticket in self:
            now = fields.Datetime.now()
            if vals.get("stage_id"):
                stage = self.env["helpdesk.ticket.stage"].browse([vals["stage_id"]])
                vals["last_stage_update"] = now
                vals["kanban_state"] = "normal"
                if stage.closed:
                    vals["closed_date"] = now
            if vals.get("user_id"):
                vals["assigned_date"] = now
        return super().write(vals)

    def action_duplicate_tickets(self):
        for ticket in self.browse(self.env.context["active_ids"]):
            ticket.copy()

    def _prepare_ticket_number(self, values):
        seq = self.env["ir.sequence"]
        if "company_id" in values:
            seq = seq.with_company(values["company_id"])
        return seq.next_by_code("helpdesk.ticket.sequence") or "/"

    def _compute_access_url(self):
        res = super()._compute_access_url()
        for item in self:
            item.access_url = f"/my/ticket/{item.id}"
        return res

    def _prepare_team_id(self, values):
        category = self.env["helpdesk.ticket.category"].browse(values["category_id"])
        if category.default_team_id:
            return category.default_team_id.id

    # ---------------------------------------------------
    # Mail gateway
    # ---------------------------------------------------

    def _track_template_parameters(self, tracked_fields):
        res = super()._track_template_parameters(tracked_fields)
        ticket = self[0]
        if "stage_id" in tracked_fields and ticket.stage_id.mail_template_id:
            res["stage_id"] = (
                ticket.stage_id.mail_template_id,
                {
                    # Need to set mass_mail so that the email will always be sent
                    "composition_mode": "mass_mail",
                    "auto_delete_keep_log": False,
                    "subtype_id": self.env["ir.model.data"]._xmlid_to_res_id(
                        "mail.mt_note"
                    ),
                    "email_layout_xmlid": "mail.mail_notification_light",
                },
            )
        return res

    @api.model
    def message_new(self, msg, custom_values=None):
        """Override message_new from mail gateway so we can set correct
        default values.
        """
        if custom_values is None:
            custom_values = {}
        defaults = {
            "name": msg.get("subject") or self.env._("No Subject"),
            "number": "/",
            "description": msg.get("body"),
            "partner_id": msg.get("author_id"),
            "email_cc": ", ".join(
                self._mail_cc_sanitized_raw_dict(msg.get("cc")).values()
            ),
        }
        defaults.update(custom_values)
        ticket = super().message_new(msg, custom_values=defaults)
        # Use mail gateway tools to search for partners to subscribe.
        # The customer is subscribed explicitly, since message_post no longer
        # subscribes external authors.
        email_list = tools.email_split(msg.get("cc") or "")
        partner_ids = ticket.partner_id.ids + [
            p.id
            for p in self.env["mail.thread"]._mail_find_partner_from_emails(
                email_list, records=ticket, force_create=False
            )
            if p
        ]
        ticket.message_subscribe(partner_ids)
        return ticket

    def _mail_cc_sanitized_raw_dict(self, cc_string):
        return {
            tools.email_normalize(email): tools.formataddr(
                (name, tools.email_normalize(email))
            )
            for name, email in tools.mail.email_split_tuples(cc_string or "")
        }

    def message_update(self, msg, update_vals=None):
        """Override message_update to subscribe partners"""
        email_list = tools.email_split(
            (msg.get("to") or "") + "," + (msg.get("cc") or "")
        )
        partner_ids = [
            p.id
            for p in self.env["mail.thread"]._mail_find_partner_from_emails(
                email_list, records=self, force_create=False
            )
            if p
        ]
        self.message_subscribe(partner_ids)
        cc_values = {}
        new_cc = self._mail_cc_sanitized_raw_dict(msg.get("cc"))
        if new_cc:
            new_cc.update(self._mail_cc_sanitized_raw_dict(self.email_cc))
            cc_values["email_cc"] = ", ".join(new_cc.values())
        cc_values.update(update_vals or {})
        return super().message_update(msg, update_vals=cc_values)

    def _message_add_suggested_recipients(self, force_primary_email=False):
        suggested = super()._message_add_suggested_recipients(
            force_primary_email=force_primary_email
        )
        try:
            for ticket in self:
                suggested[ticket.id]["email_to_lst"] += (
                    tools.mail.email_split_and_format_normalize(ticket.email_cc)
                )
                if ticket.partner_id:
                    suggested[ticket.id]["partners"] |= ticket.partner_id
                elif ticket.partner_email:
                    suggested[ticket.id]["email_to_lst"] += (
                        tools.mail.email_split_and_format_normalize(
                            ticket.partner_email
                        )
                    )
        except AccessError:
            # no read access rights -> just ignore suggested recipients because this
            # imply modifying followers
            return suggested
        return suggested

    def _notify_get_reply_to(self, default=None, author_id=False):
        """Override to set alias of tasks to their team if any."""
        aliases = (
            self.sudo()
            .mapped("team_id")
            ._notify_get_reply_to(
                default=default,
                author_id=author_id,
            )
        )
        res = {ticket.id: aliases.get(ticket.team_id.id) for ticket in self}
        leftover = self.filtered(lambda rec: not rec.team_id)
        if leftover:
            res.update(
                super(HelpdeskTicket, leftover)._notify_get_reply_to(
                    default=default,
                    author_id=author_id,
                )
            )
        return res
