import {Interaction} from "@web/public/interaction";
import {_t} from "@web/core/l10n/translation";
import {humanNumber} from "@web/core/utils/numbers";
import {registry} from "@web/core/registry";

export class NewTicket extends Interaction {
    static selector = "form[action='/submitted/ticket']";
    dynamicContent = {
        'input[name="attachment"]': {"t-on-change": this._onChangeAttachment},
        _root: {"t-on-submit": this._onSubmit},
    };

    _onSubmit(ev) {
        const btn = this.el.querySelector("button[type='submit']");
        if (btn.disabled) {
            ev.preventDefault();
            return;
        }
        btn.disabled = true;
    }

    _onChangeAttachment(ev) {
        ev.preventDefault();
        const attachment_input = this.el.querySelector("#attachment");
        const information_input = this.el.querySelector("#attachment_information");
        information_input.style.display = "none";
        const max_upload_size = parseInt(
            attachment_input.getAttribute("max_upload_size"),
            10
        );
        const dt = new DataTransfer();
        for (const file of attachment_input.files) {
            if (file.size > max_upload_size) {
                information_input.textContent = _t(
                    "The selected file (%sB) is over the maximum allowed file size (%sB).",
                    humanNumber(file.size),
                    humanNumber(max_upload_size)
                );
                information_input.style.display = "";
            } else {
                dt.items.add(file);
            }
        }
        attachment_input.files = dt.files;
    }
}

registry.category("public.interactions").add("helpdesk_mgmt.new_ticket", NewTicket);
