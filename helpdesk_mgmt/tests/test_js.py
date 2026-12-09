# Copyright 2025 Dixmit
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import odoo

from odoo.addons.web.tests.test_js import WebSuite


@odoo.tests.tagged("post_install", "-at_install")
class TestHelpdesMgmtJs(WebSuite):
    """Test Automation OCA"""

    def _get_hoot_filters(self, addons_from_asset_bundle, available_modules):
        return super()._get_hoot_filters(addons_from_asset_bundle, ["helpdesk_mgmt"])

    def test_helpdesk_mgmt(self, modules):
        self.test_unit_desktop(modules)
