from odoo import _, fields
from odoo.exceptions import AccessError
from odoo.http import request

from odoo.addons.portal.controllers.portal import CustomerPortal


class TicketPortal(CustomerPortal):
    def _document_check_access(self, model_name, document_id, access_token=None):
        document = super()._document_check_access(model_name, document_id, access_token)

        if (
            model_name == "helpdesk.ticket"
            and document.token_expiration
            and document.token_expiration < fields.Datetime.now()
            and not document.with_user(request.env.user).has_access("read")
        ):
            raise AccessError(_("This ticket access link has expired."))

        return document
