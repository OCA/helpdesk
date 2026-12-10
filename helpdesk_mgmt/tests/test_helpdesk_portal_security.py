# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import hashlib

from .test_helpdesk_portal import TestHelpdeskPortalBase


class TestHelpdeskPortalSecurity(TestHelpdeskPortalBase):
    def test_attachment_upload_keeps_original_bytes(self):
        payload = b"Maintenance photo placeholder: kitchen leak.\n"
        self.authenticate("portal", "portal")
        response = self.url_open(
            "/submitted/ticket",
            data={
                "category": self.portal_category.id,
                "csrf_token": self.csrf_token(),
                "subject": "Uploaded repair evidence",
                "description": "Leaking sink",
            },
            files={"attachment": ("repair.txt", payload, "text/plain")},
        )
        self.assertEqual(response.status_code, 200)
        ticket = self.env["helpdesk.ticket"].search(
            [("name", "=", "Uploaded repair evidence")]
        )
        self.assertEqual(len(ticket), 1)
        attachment = ticket.attachment_ids
        self.assertEqual(len(attachment), 1)
        self.assertEqual(attachment.file_size, len(payload))
        self.assertEqual(attachment.raw.content, payload)
        self.assertEqual(attachment.checksum, hashlib.sha1(payload).hexdigest())
        self.assertIn("repair.txt", response.text)

    def test_cannot_download_unrelated_attachment(self):
        partner = self.env["res.partner"].create({"name": "Unrelated attachment owner"})
        ticket = self._create_ticket(partner, "private ticket")
        attachment = self.env["ir.attachment"].create(
            {
                "name": "private.txt",
                "raw": b"private request details",
                "res_model": "helpdesk.ticket",
                "res_id": ticket.id,
            }
        )
        self.authenticate("portal", "portal")
        response = self.url_open(
            f"/web/content/{attachment.id}?download=true", allow_redirects=False
        )
        self.assertIn(response.status_code, (403, 404))
        self.assertNotIn(b"private request details", response.content)
