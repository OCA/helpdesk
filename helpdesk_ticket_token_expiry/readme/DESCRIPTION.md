This module limits how long anonymous users can access a helpdesk ticket through
an access token.

When a ticket is created by email or another mail gateway source from a partner
without a related portal user, the module sets an expiration date on the ticket.
The number of days before expiry is configurable through the system parameter
`helpdesk_ticket_token_expiry.expiration_days`.