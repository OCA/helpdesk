# Copyright 2026 Nitrokey GmbH
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Helpdesk Ticket Send & Change Stage",
    "summary": "Send a message and move the ticket to a configured stage",
    "version": "18.0.1.0.0",
    "category": "Helpdesk",
    "website": "https://github.com/OCA/helpdesk",
    "author": "Nitrokey, Odoo Community Association (OCA)",
    "license": "AGPL-3",
    "application": False,
    "installable": True,
    "depends": ["helpdesk_mgmt"],
    "data": [
        "views/helpdesk_ticket_team.xml",
        "wizard/mail_compose_message_views.xml",
    ],
    "demo": [
        "demo/helpdesk_ticket_team_demo.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "helpdesk_ticket_send_change_stage/static/src/**/*",
        ],
    },
}
