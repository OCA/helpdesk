import {Component, useProps} from "@odoo/owl";
import {router} from "@web/core/browser/router";
import {_t} from "@web/core/l10n/translation";
import {registry} from "@web/core/registry";
import {standardFieldProps} from "@web/views/fields/standard_field_props";

class OpenTabField extends Component {
    static template = "helpdesk_ticket_open_tab.OpenTabField";
    props = useProps(standardFieldProps);

    get url() {
        return router.stateToUrl({
            model: "helpdesk.ticket",
            resId: this.props.record.resId,
        });
    }
}

registry.category("fields").add("helpdesk_ticket_open_tab", {
    component: OpenTabField,
    displayName: _t("Open in new tab"),
    supportedTypes: ["integer"],
});
