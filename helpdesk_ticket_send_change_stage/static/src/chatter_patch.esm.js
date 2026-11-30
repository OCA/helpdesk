import {Chatter} from "@mail/chatter/web_portal/chatter";
import {patch} from "@web/core/utils/patch";
import {toRaw} from "@odoo/owl";

patch(Chatter.prototype, {
    _helpdeskReloadIfStageChanged() {
        const thread = toRaw(this.state.thread);
        if (thread?.helpdeskStageChanged) {
            thread.helpdeskStageChanged = false;
            this.reloadParentView();
        }
    },

    onPostCallback() {
        super.onPostCallback(...arguments);
        this._helpdeskReloadIfStageChanged();
    },

    onCloseFullComposerCallback() {
        super.onCloseFullComposerCallback(...arguments);
        this._helpdeskReloadIfStageChanged();
    },
});
