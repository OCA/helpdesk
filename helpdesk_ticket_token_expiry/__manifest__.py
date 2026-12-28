# Copyright 2025 APSL-Nagarro
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Helpdesk Ticket Token Expiry",
    "summary": "Expire anonymous helpdesk ticket access tokens",
    "version": "18.0.1.0.0",
    "category": "Helpdesk",
    "website": "https://github.com/OCA/helpdesk",
    "author": "Odoo Community Association (OCA), APSL-Nagarro",
    "license": "AGPL-3",
    "application": False,
    "installable": True,
    "development_status": "Alpha",
    "depends": ["helpdesk_mgmt"],
    "data": [
        "data/ir_config_parameter.xml",
        "views/helpdesk_ticket_views.xml",
    ],
}
