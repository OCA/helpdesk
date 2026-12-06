# Copyright 2025 Baboum
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
{
    "name": "Helpdesk Notify User Assignment",
    "summary": "Notify users by e-mail when a helpdesk ticket is assigned to "
    "or taken from them",
    "version": "19.0.1.0.0",
    "author": "Baboum, Odoo Community Association (OCA)",
    "website": "https://github.com/OCA/helpdesk",
    "license": "AGPL-3",
    "category": "After-Sales",
    "depends": ["helpdesk_mgmt"],
    "data": [
        "data/mail_template.xml",
    ],
    "installable": True,
}
