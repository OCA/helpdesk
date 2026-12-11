# Copyright 2024 Antoni Marroig(APSL-Nagarro)<amarroig@apsl.net>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Helpdesk Ticket Open Tab",
    "version": "20.0.1.0.0",
    "category": "Helpdesk",
    "website": "https://github.com/OCA/helpdesk",
    "author": "Antoni Marroig, APSL-Nagarro, Odoo Community Association (OCA)",
    "maintainers": ["peluko00"],
    "license": "AGPL-3",
    "application": False,
    "installable": True,
    "depends": [
        "helpdesk_mgmt",
    ],
    "assets": {
        "web.assets_backend": [
            "helpdesk_ticket_open_tab/static/src/fields/open_tab/open_tab.esm.js",
            "helpdesk_ticket_open_tab/static/src/fields/open_tab/open_tab.xml",
        ],
    },
    "data": [
        "views/helpdesk_ticket_views.xml",
    ],
}
