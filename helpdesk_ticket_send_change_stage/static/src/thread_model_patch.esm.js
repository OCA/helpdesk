import {Thread} from "@mail/core/common/thread_model";
import {patch} from "@web/core/utils/patch";

patch(Thread.prototype, {
    setup() {
        super.setup(...arguments);
        /** @type {{id: Number, name: String}|false} */
        this.helpdeskSendTargetStage = false;
        this.helpdeskStageChanged = false;
    },
});
