import logging
from urllib.parse import urlencode

import werkzeug
from werkzeug.exceptions import BadRequest, Forbidden

from odoo import http
from odoo.exceptions import AccessError, MissingError
from odoo.http import request
from odoo.tools import plaintext2html

from odoo.addons.portal.controllers.portal import CustomerPortal

_logger = logging.getLogger(__name__)


class HelpdeskTicketController(http.Controller):
    @http.route("/ticket/close", type="http", auth="user")
    def support_ticket_close(self, **kw):
        """Close the support ticket"""
        values = {}
        for field_name, field_value in kw.items():
            if field_name.endswith("_id"):
                values[field_name] = int(field_value)
            else:
                values[field_name] = field_value
        access_token = values.get("access_token")
        try:
            # same check as the ticket portal page: record rules or a valid token
            ticket_sudo = CustomerPortal()._document_check_access(
                "helpdesk.ticket", values["ticket_id"], access_token=access_token
            )
        except (AccessError, MissingError):
            return werkzeug.utils.redirect("/my")
        stage = http.request.env["helpdesk.ticket.stage"].browse(values.get("stage_id"))
        if stage.close_from_portal:  # protect against invalid target stage request
            # ticket_sudo runs as OdooBot (_document_check_access uses
            # with_user(SUPERUSER_ID), not sudo()): write as the caller so the
            # chatter shows who closed the ticket. with_user() drops sudo.
            ticket_sudo.with_user(request.env.user).sudo().stage_id = values.get(
                "stage_id"
            )

        # keep the token the page was opened with; get_portal_url() would create
        # and expose the ticket's own token
        ticket_url = ticket_sudo.access_url
        if access_token:
            ticket_url += "?" + urlencode({"access_token": access_token})
        return werkzeug.utils.redirect(ticket_url)

    @staticmethod
    def _parse_submitted_id(value):
        """Cast a submitted record id, rejecting a non-numeric one."""
        try:
            return int(value)
        except (TypeError, ValueError) as error:
            raise BadRequest() from error

    def _get_portal_choice(self, records, value):
        """Resolve a submitted id against the records the portal offers."""
        if not value:
            return records.browse()
        choice = records.browse(self._parse_submitted_id(value)) & records
        if not choice:
            raise Forbidden()
        return choice

    def _get_teams(self, company=None):
        company = company or request.env.company
        team_model = http.request.env["helpdesk.ticket.team"]
        domain = [
            ("active", "=", True),
            ("show_in_portal", "=", True),
            ("company_id", "in", [False, company.id]),
        ]
        return (
            team_model.with_company(company).search(domain)
            if company.helpdesk_mgmt_portal_select_team
            else team_model
        )

    def _get_categories(self, **kw):
        company = request.env.company
        category_model = http.request.env["helpdesk.ticket.category"]
        domain = [("active", "=", True), ("show_in_portal", "=", True)]
        return (
            category_model.with_company(company.id).search(domain)
            if http.request.env.user.company_id.helpdesk_mgmt_portal_select_category
            else category_model
        )

    @http.route("/new/ticket", type="http", auth="user", website=True)
    def create_new_ticket(self, **kw):
        values = self._get_create_new_ticket_values(**kw)
        return http.request.render("helpdesk_mgmt.portal_create_ticket", values)

    def _get_create_new_ticket_values(self, **kw):
        session_info = http.request.env["ir.http"].session_info()
        company = request.env.company
        email = http.request.env.user.email
        name = http.request.env.user.name
        company = request.env.company
        return {
            "categories": self._get_categories(**kw),
            "teams": self._get_teams(),
            "email": email,
            "name": name,
            "ticket_team_id_required": (company.helpdesk_mgmt_portal_team_id_required),
            "ticket_category_id_required": (
                company.helpdesk_mgmt_portal_category_id_required
            ),
            "max_upload_size": session_info["max_file_upload_size"],
        }

    def _prepare_submit_ticket_vals(self, **kw):
        category = self._get_portal_choice(
            self._get_categories(**kw), kw.get("category")
        )
        company = category.company_id or http.request.env.company
        vals = {
            "company_id": company.id,
            "category_id": category.id,
            "description": plaintext2html(kw.get("description")),
            "name": kw.get("subject"),
            "attachment_ids": False,
            "channel_id": request.env.ref(
                "helpdesk_mgmt.helpdesk_ticket_channel_web", False
            ).id,
            "partner_id": request.env.user.partner_id.id,
            "partner_name": request.env.user.partner_id.name,
            "partner_email": request.env.user.partner_id.email,
            "user_id": False,
        }
        team = http.request.env["helpdesk.ticket.team"]
        if company.helpdesk_mgmt_portal_select_team and kw.get("team"):
            team = self._get_portal_choice(
                self._get_teams(company=company), kw.get("team")
            )
            vals["team_id"] = team.id
        # Need to set stage_id so that the _track_template() method is called
        # and the mail is sent automatically if applicable
        vals["stage_id"] = team._get_applicable_stages()[:1].id
        return vals

    @http.route(
        "/submitted/ticket",
        type="http",
        auth="user",
        website=True,
        methods=["POST"],
        csrf=True,
    )
    def submit_ticket(self, **kw):
        vals = self._prepare_submit_ticket_vals(**kw)
        new_ticket = request.env["helpdesk.ticket"].sudo().create(vals)
        new_ticket.message_subscribe(partner_ids=request.env.user.partner_id.ids)
        if kw.get("attachment"):
            for c_file in request.httprequest.files.getlist("attachment"):
                data = c_file.read()
                if c_file.filename:
                    request.env["ir.attachment"].sudo().create(
                        {
                            "name": c_file.filename,
                            "raw": data,
                            "res_model": "helpdesk.ticket",
                            "res_id": new_ticket.id,
                        }
                    )
        return werkzeug.utils.redirect(f"/my/ticket/{new_ticket.id}")
