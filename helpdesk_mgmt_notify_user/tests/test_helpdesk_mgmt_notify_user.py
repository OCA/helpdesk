# Copyright 2026 Baboum
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo.addons.mail.tests.common import MailCommon, mail_new_test_user


class TestHelpdeskMgmtNotifyUser(MailCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user_one = mail_new_test_user(
            cls.env,
            login="helpdesk_one",
            name="Helpdesk One",
            email="one@example.com",
            groups="helpdesk_mgmt.group_helpdesk_user",
        )
        cls.user_two = mail_new_test_user(
            cls.env,
            login="helpdesk_two",
            name="Helpdesk Two",
            email="two@example.com",
            groups="helpdesk_mgmt.group_helpdesk_user",
        )
        cls.ticket = cls.env["helpdesk.ticket"].create(
            {
                "name": "Printer on fire",
                "description": "Please help",
                "user_id": cls.user_one.id,
            }
        )
        cls.subject_new = "New assigned ticket: Printer on fire"
        cls.subject_old = 'Change of assignee on ticket "Printer on fire"'

    def _recipients_by_subject(self):
        return {mail["subject"]: mail["email_to"] for mail in self._mails}

    def test_reassign_notifies_both_assignees(self):
        with self.mock_mail_gateway():
            self.ticket.write({"user_id": self.user_two.id})
        self.assertEqual(self.ticket.former_user_id, self.user_one)
        recipients = self._recipients_by_subject()
        self.assertIn(self.subject_new, recipients)
        self.assertIn("two@example.com", str(recipients[self.subject_new]))
        self.assertIn(self.subject_old, recipients)
        self.assertIn("one@example.com", str(recipients[self.subject_old]))

    def test_new_assignee_not_notified_of_own_change(self):
        with self.mock_mail_gateway():
            self.ticket.with_user(self.user_two).write({"user_id": self.user_two.id})
        recipients = self._recipients_by_subject()
        self.assertNotIn(self.subject_new, recipients)
        self.assertIn(self.subject_old, recipients)

    def test_previous_assignee_not_notified_of_own_change(self):
        with self.mock_mail_gateway():
            self.ticket.with_user(self.user_one).write({"user_id": self.user_two.id})
        recipients = self._recipients_by_subject()
        self.assertIn(self.subject_new, recipients)
        self.assertNotIn(self.subject_old, recipients)

    def test_other_change_sends_nothing(self):
        with self.mock_mail_gateway():
            self.ticket.write({"name": "Printer still on fire"})
        self.assertFalse(self._recipients_by_subject())
        self.assertFalse(self.ticket.former_user_id)
