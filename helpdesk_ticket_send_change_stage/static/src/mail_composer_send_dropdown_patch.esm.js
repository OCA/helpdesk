import {_t} from "@web/core/l10n/translation";
import {patch} from "@web/core/utils/patch";
import {registry} from "@web/core/registry";

const MailComposerSendDropdown = registry
    .category("view_widgets")
    .get("mail_composer_send_dropdown").component;

patch(MailComposerSendDropdown.prototype, {
    get helpdeskTargetStage() {
        const data = this.props.record.data;
        if (data.subtype_is_log) {
            return false;
        }
        return data.helpdesk_send_target_stage_name || false;
    },

    get helpdeskSendAndChangeText() {
        return _t("Send & Change to %s", this.helpdeskTargetStage);
    },

    async onClickHelpdeskSendAndChangeStage() {
        await this.props.record.update({helpdesk_change_stage: true});
        this._helpdeskMarkThreadStageChanged();
        return this.onClickSend();
    },

    async onClickHelpdeskPlainSend() {
        if (this.props.record.data.helpdesk_change_stage) {
            await this.props.record.update({helpdesk_change_stage: false});
        }
        return this.onClickSend();
    },

    _helpdeskMarkThreadStageChanged() {
        const {model, res_ids: resIds} = this.props.record.data;
        let ids = [];
        try {
            ids = JSON.parse(resIds || "[]");
        } catch {
            return;
        }
        if (!Array.isArray(ids) || ids.length !== 1) {
            return;
        }
        const thread = this.env.services["mail.store"].Thread.get({model, id: ids[0]});
        if (thread) {
            thread.helpdeskStageChanged = true;
        }
    },
});
