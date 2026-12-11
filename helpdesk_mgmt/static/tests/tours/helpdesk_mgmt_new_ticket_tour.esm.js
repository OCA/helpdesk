import {registry} from "@web/core/registry";

registry.category("web_tour.tours").add("helpdesk_mgmt_new_ticket_tour", {
    url: "/my",
    steps: () => [
        {
            content: "Open the new ticket form",
            trigger: "button[name='create_new_ticket']",
            run: "click",
            expectUnloadPage: true,
        },
        {
            content: "Wait for the form to be ready",
            trigger: "body[is-ready='true'] form[action='/submitted/ticket']",
        },
        {
            content: "Choose the category",
            trigger: "select[name='category']",
            run: "selectByLabel Portal Test Category",
        },
        {
            content: "Write the subject",
            trigger: "input[name='subject']",
            run: "edit Ticket from the tour",
        },
        {
            content: "Write the description",
            trigger: "textarea[name='description']",
            run: "edit The kitchen sink is leaking",
        },
        {
            content: "Attach a file",
            trigger: "input[name='attachment']",
            async run({inputFiles}) {
                const file = new File(["tour attachment"], "tour.txt", {
                    type: "text/plain",
                });
                await inputFiles("input[name='attachment']", [file]);
            },
        },
        {
            content: "Submit the ticket",
            trigger: "button[type='submit']",
            run: "click",
            expectUnloadPage: true,
        },
        {
            content: "The ticket page lists the attachment",
            trigger: ".oe_attachment_name:contains('tour.txt')",
        },
    ],
});
