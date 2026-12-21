import {Composer} from "@mail/core/common/composer";
import {_t} from "@web/core/l10n/translation";
import {patch} from "@web/core/utils/patch";
import {toRaw} from "@odoo/owl";

patch(Composer.prototype, {
    get helpdeskTargetStage() {
        const thread = this.thread;
        if (
            !thread ||
            thread.model !== "helpdesk.ticket" ||
            this.props.type === "note" ||
            this.props.composer.message
        ) {
            return false;
        }
        return thread.helpdeskSendTargetStage || false;
    },

    get helpdeskSendAndChangeText() {
        return _t("Send & Change to %s", this.helpdeskTargetStage.name);
    },

    async onClickHelpdeskPlainSend() {
        this.helpdeskPlainSend = true;
        try {
            await this.sendMessage();
        } finally {
            this.helpdeskPlainSend = false;
        }
    },

    async _sendMessage(value, postData, extraData) {
        if (!this.helpdeskTargetStage || this.helpdeskPlainSend) {
            return super._sendMessage(...arguments);
        }
        const thread = toRaw(this.thread);
        const result = await super._sendMessage(value, postData, {
            ...extraData,
            context: {...extraData?.context, helpdesk_send_change_stage: true},
        });
        thread.helpdeskStageChanged = true;
        return result;
    },
});
