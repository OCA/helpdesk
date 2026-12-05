import time

from odoo import tools
from odoo.tests import Form, RecordCapturer

from .common import TestHelpdeskTicketBase
from .test_helpdesk_fetchmail import EMAIL_TPL


class TestHelpdeskTicket(TestHelpdeskTicketBase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ticket = cls.ticket_a_unassigned

    def test_helpdesk_ticket_team_company(self):
        ticket_a = self.env["helpdesk.ticket"].create(
            {
                "name": "Test ticket A",
                "team_id": self.team_a.id,
                "description": "description",
            }
        )
        self.assertEqual(ticket_a.company_id, self.company)
        self.team_b.with_user(self.manager).company_id = False
        ticket_b = self.env["helpdesk.ticket"].create(
            {
                "name": "Test ticket b",
                "team_id": self.team_b.id,
                "description": "description",
            }
        )
        self.assertEqual(ticket_b.company_id, self.company)

    def test_helpdesk_ticket_team_company_extra(self):
        company = self.env["res.company"].sudo().create({"name": "Test company"})
        team = (
            self.env["helpdesk.ticket.team"]
            .with_user(self.manager)
            .create({"name": "Test team", "company_id": False})
        )
        ticket = (
            self.env["helpdesk.ticket"]
            .with_company(company)
            .create(
                {
                    "name": "Test ticket",
                    "team_id": team.id,
                    "description": "description",
                }
            )
        )
        self.assertEqual(ticket.company_id, company)
        team.company_id = self.company
        ticket = (
            self.env["helpdesk.ticket"]
            .with_company(company)
            .create(
                {
                    "name": "Test ticket",
                    "team_id": team.id,
                    "description": "description",
                }
            )
        )
        self.assertEqual(ticket.company_id, self.company)

    def test_helpdesk_ticket_datetimes(self):
        old_stage_update = self.ticket.last_stage_update
        self.assertTrue(
            self.ticket.last_stage_update,
            "Helpdesk Ticket: Helpdesk ticket should "
            "have a last_stage_update at all times.",
        )
        self.assertFalse(
            self.ticket.closed_date,
            "Helpdesk Ticket: No closed date should be set for a non closed ticket.",
        )
        time.sleep(1)
        self.ticket.write({"stage_id": self.stage_closed.id})
        self.assertTrue(
            self.ticket.closed_date,
            "Helpdesk Ticket: A closed ticket should have a closed_date value.",
        )
        self.assertTrue(
            old_stage_update < self.ticket.last_stage_update,
            "Helpdesk Ticket: The last_stage_update "
            "should be updated at every stage_id "
            "change.",
        )
        self.ticket.write({"user_id": self.user.id})
        self.assertTrue(
            self.ticket.assigned_date,
            "Helpdesk Ticket: An assigned ticket should contain a assigned_date.",
        )

    def test_helpdesk_ticket_number(self):
        self.assertNotEqual(
            self.ticket.number,
            "/",
            "Helpdesk Ticket: A ticket should have a number.",
        )
        ticket_number_1 = int(self.ticket._prepare_ticket_number(values={})[2:])
        ticket_number_2 = int(self.ticket._prepare_ticket_number(values={})[2:])
        self.assertEqual(ticket_number_1 + 1, ticket_number_2)

    def test_helpdesk_ticket_copy(self):
        old_ticket_number = self.ticket.number
        copy_ticket_number = self.ticket.copy().number
        self.assertTrue(
            copy_ticket_number != "/" and old_ticket_number != copy_ticket_number,
            "Helpdesk Ticket: A new ticket can not "
            "have the same number than the origin ticket.",
        )

    def test_helpdesk_ticket_message_new(self):
        Partner = self.env["res.partner"]
        Ticket = self.env["helpdesk.ticket"]

        newPartner = Partner.sudo().create(
            {
                "name": "Jill",
                "email": "jill@example.com",
            }
        )
        title = "Test Helpdesk ticket message new"
        msg_id = "0000000000007c50e905cf5b1f2a@example.com"
        msg_dict = {
            "message_id": msg_id,
            "subject": title,
            "email_from": "Bob <bob@example.com>",
            "to": "jill@example.com",
            "cc": "sally@example.com",
            "recipients": "jill@example.com+sally@example.com",
            "partner_ids": [newPartner.id],
            "body": "This the body",
            "date": "2021-10-10",
        }
        t = Ticket.message_new(msg_dict)
        self.assertEqual(t.name, title, "The ticket should have the correct title.")
        self.assertEqual(t.email_cc, "sally@example.com")

        title = "New title"
        update_vals = {"name": title}
        t.message_update(msg_dict, update_vals)
        self.assertEqual(
            t.name, title, "The ticket should have the correct (new) title."
        )

    def test_message_update_preserves_and_suggests_cc(self):
        ticket = self.ticket
        ticket.email_cc = "Sally <sally@example.com>"
        ticket.message_update({"cc": "BOB@example.com, sally@example.com"})
        self.assertEqual(
            set(tools.email_split(ticket.email_cc)),
            {"sally@example.com", "bob@example.com"},
        )
        recipients = ticket._message_add_suggested_recipients()[ticket.id]
        self.assertTrue(
            {"sally@example.com", "bob@example.com"}.issubset(
                set(tools.email_split(", ".join(recipients["email_to_lst"])))
            )
        )

    def test_ticket_with_team_stage(self):
        self.new_stage.with_user(self.manager).team_ids = [
            (6, 0, [self.team_a.id, self.team_b.id])
        ]
        in_progress_stage = self.env.ref(
            "helpdesk_mgmt.helpdesk_ticket_stage_in_progress"
        )
        in_progress_stage.with_user(self.manager).team_ids = [(6, 0, [self.team_b.id])]
        new_ticket = self.env["helpdesk.ticket"].create(
            {
                "name": "New Ticket",
                "description": "Description",
                "team_id": self.team_a.id,
                "user_id": self.user.id,
                "priority": "1",
            }
        )
        self.assertEqual(new_ticket.stage_id, self.new_stage)
        self.new_stage.with_user(self.manager).team_ids = [(6, 0, [self.team_a.id])]
        new_ticket.team_id = self.team_b
        self.assertEqual(new_ticket.stage_id, in_progress_stage)
        self.new_stage.with_user(self.manager).team_ids = False
        new_ticket.team_id = False
        self.assertEqual(new_ticket.stage_id, self.new_stage)

    def test_ticket_without_team(self):
        new_ticket = self.env["helpdesk.ticket"].create(
            {
                "name": "New Ticket",
                "description": "Description",
                "user_id": self.user.id,
                "priority": "1",
            }
        )
        self.assertEqual(self.new_stage, new_ticket.stage_id)

    def test_ticket_default_user_team(self):
        """The ticket should take the current user
        and the first team assigned to that user
        """
        new_ticket = (
            self.env["helpdesk.ticket"]
            .with_user(self.user_own)
            .create(
                {
                    "name": "New Ticket",
                    "description": "Description",
                }
            )
        )
        self.assertEqual(new_ticket.user_id, self.user_own)
        self.assertEqual(new_ticket.team_id, self.team_a)
        # Change the user to another one with the same team
        # the team should remain unchanged
        new_ticket.user_id = self.user
        self.assertEqual(new_ticket.team_id, self.team_a)
        new_team = (
            self.env["helpdesk.ticket.team"]
            .with_user(self.manager)
            .create({"name": "New Team"})
        )
        # Change the team to another one where the user is not assigned.
        # The user should be removed from the ticket.
        # Use sudo to avoid access rights issues,
        # because the user only belongs to the group `group_helpdesk_user_own`.
        with Form(new_ticket.sudo()) as new_ticket_form:
            new_ticket_form.team_id = new_team
            self.assertFalse(new_ticket_form.user_id)

    def test_ticket_auto_assign(self):
        self.company.sudo().helpdesk_mgmt_ticket_auto_assign = True
        ticket_a = (
            self.env["helpdesk.ticket"]
            .with_user(self.user_own)
            .create(
                {
                    "name": "New Ticket A",
                    "description": "Description",
                }
            )
        )
        self.assertEqual(ticket_a.user_id, self.user_own)
        self.company.sudo().helpdesk_mgmt_ticket_auto_assign = False
        ticket_b = (
            self.env["helpdesk.ticket"]
            .with_user(self.user_team)
            .create(
                {
                    "name": "New Ticket B",
                    "description": "Description",
                }
            )
        )
        self.assertFalse(ticket_b.user_id)

    def test_helpdesk_ticket_duplicates(self):
        self.env.company.sudo().helpdesk_mgmt_duplicate_tracking = True
        self.env.company.sudo().helpdesk_mgmt_duplicate_ticket_stage_id = self.env.ref(
            "helpdesk_mgmt.helpdesk_ticket_stage_rejected"
        )
        wizard_action = self.ticket.action_open_duplicate_wizard()
        with Form.from_action(self.env, wizard_action) as wizard:
            wizard.duplicate_of_id = self.ticket_b_unassigned
            wizard_rec = wizard.save()
        wizard_rec.action_confirm()
        self.assertEqual(self.ticket.duplicate_id, self.ticket_b_unassigned)
        self.assertIn(self.ticket_b_unassigned.duplicate_ids, self.ticket)

    def test_ticket_change_user_no_stage_reset(self):
        in_progress_stage = self.env.ref(
            "helpdesk_mgmt.helpdesk_ticket_stage_in_progress"
        )
        new_ticket = self._create_ticket(self.team_a, user=self.user_own)
        with Form(new_ticket.sudo()) as new_ticket_form:
            new_ticket_form.stage_id = in_progress_stage
            new_ticket_form.user_id = self.user
        self.assertEqual(new_ticket_form.stage_id, in_progress_stage)

    def test_form_creation(self):
        """A Ticket can be created using Form."""
        ticket_form = Form(self.env["helpdesk.ticket"])
        ticket_form.name = "Test Ticket"
        ticket_form.description = "It does not work on my machine"
        self.assertTrue(ticket_form.save())

    def test_mail_template_stage_changed(self):
        """The stage changed template addresses the email recipient."""
        # Arrange
        template = self.env.ref("helpdesk_mgmt.changed_stage_template")
        stage = self.env.ref("helpdesk_mgmt.helpdesk_ticket_stage_in_progress")
        stage.with_user(self.manager).mail_template_id = template
        customer_id = self.env["res.partner"].sudo().name_create("Test Customer")[0]
        no_contact_ticket = self.ticket.with_context(
            mail_notrack=False,
            tracking_disable=False,
        ).copy()
        partner_id_ticket = no_contact_ticket.copy(default={"partner_id": customer_id})
        partner_name_ticket = no_contact_ticket.copy(
            default={"partner_name": "Customer name"}
        )
        tickets = no_contact_ticket | partner_id_ticket | partner_name_ticket
        # Act
        with RecordCapturer(self.env["mail.mail"].sudo(), []) as capture_emails:
            tickets.stage_id = stage
            # Emails are sent in a precommit hook,
            # that in tests is usually not executed
            self.env.cr.precommit.run()
        # Assert
        emails = capture_emails.records
        expected_greetings = {
            no_contact_ticket: "Hello ,",
            partner_id_ticket: f"Hello {partner_id_ticket.partner_id.name}",
            partner_name_ticket: f"Hello {partner_name_ticket.partner_name}",
        }
        for ticket, expected_greeting in expected_greetings.items():
            greeting_email = emails.filtered(
                lambda email, record=ticket: (
                    email.res_id == record.id and email.model == record._name
                )
            )
            self.assertIn(expected_greeting, greeting_email.body_html)

    def _get_ticket_mails(self, ticket):
        return (
            self.env["mail.mail"]
            .sudo()
            .search([("model", "=", "helpdesk.ticket"), ("res_id", "=", ticket.id)])
        )

    def test_create_ticket_with_mail_template(self):
        new_stage = self.env.ref("helpdesk_mgmt.helpdesk_ticket_stage_new")
        new_stage.with_user(self.manager).team_ids = [(6, 0, [self.team_a.id])]
        new_stage.with_user(self.manager).mail_template_id = self.env.ref(
            "helpdesk_mgmt.closed_ticket_template"
        )
        ticket = (
            self.env["helpdesk.ticket"]
            .with_context(tracking_disable=False, mail_notrack=False)
            .create(
                {
                    "name": "I'm a robot, hello",
                    "team_id": self.team_a.id,
                    "stage_id": new_stage.id,
                    "description": "Description",
                }
            )
        )
        self.env.cr.flush()
        ticket_good_reception = self._get_ticket_mails(ticket)
        self.assertEqual(len(ticket_good_reception), 1)
        self.assertIn("closed", ticket_good_reception.subject)

    def test_create_ticket_from_alias_mail(self):
        server = (
            self.env["fetchmail.server"]
            .sudo()
            .create(
                {
                    "name": "Demo server",
                    "server_type": "pop",
                    "server": "pop3.example.com",
                }
            )
        )
        new_stage = self.env.ref("helpdesk_mgmt.helpdesk_ticket_stage_new")
        new_stage.with_user(self.manager).team_ids = [(6, 0, [self.team_a.id])]
        new_stage.with_user(self.manager).mail_template_id = self.env.ref(
            "helpdesk_mgmt.closed_ticket_template"
        )
        email = "from@me.com"
        ticket = (
            self.env["mail.thread"]
            .with_context(
                default_fetchmail_server_id=server.id,
                tracking_disable=False,
                mail_notrack=False,
            )
            .message_process(
                "helpdesk.ticket",
                EMAIL_TPL.format(
                    email_from=email,
                    to="team_a_alias@example.com",
                    cc=email,
                    subject="Hello Ticket",
                    msg_id="<test@example.com>",
                ),
                custom_values={"team_id": self.team_a.id},
            )
        )
        self.env.cr.flush()
        self.assertEqual(ticket.stage_id, new_stage)
        ticket_good_reception = self._get_ticket_mails(ticket)
        self.assertEqual(len(ticket_good_reception), 1)
        self.assertIn("closed", ticket_good_reception.subject)
