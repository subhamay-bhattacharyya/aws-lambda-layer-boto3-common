"""Sending email through Amazon SES."""

import json
from typing import Any, Union

from common.core.clients import get_ses_client

_CHARSET = "UTF-8"


def _as_list(value: Union[str, list[str], None]) -> list[str]:
    if value is None:
        return []
    return [value] if isinstance(value, str) else list(value)


def _destination(to, cc, bcc) -> dict[str, list[str]]:
    destination = {"ToAddresses": _as_list(to)}
    if cc:
        destination["CcAddresses"] = _as_list(cc)
    if bcc:
        destination["BccAddresses"] = _as_list(bcc)
    return destination


def send_email(
    source: str,
    to: Union[str, list[str]],
    subject: str,
    body_text: Union[str, None] = None,
    body_html: Union[str, None] = None,
    cc: Union[str, list[str], None] = None,
    bcc: Union[str, list[str], None] = None,
    reply_to: Union[str, list[str], None] = None,
    configuration_set: Union[str, None] = None,
) -> str:
    """Sends a formatted email and returns its MessageId.

    At least one of body_text or body_html is required. The source address must be
    verified in SES, and the account must be out of the SES sandbox to send to
    unverified recipients.
    """
    if not body_text and not body_html:
        raise ValueError("send_email needs body_text, body_html or both")

    body: dict[str, Any] = {}
    if body_text:
        body["Text"] = {"Data": body_text, "Charset": _CHARSET}
    if body_html:
        body["Html"] = {"Data": body_html, "Charset": _CHARSET}

    kwargs: dict[str, Any] = {
        "Source": source,
        "Destination": _destination(to, cc, bcc),
        "Message": {"Subject": {"Data": subject, "Charset": _CHARSET}, "Body": body},
    }
    if reply_to:
        kwargs["ReplyToAddresses"] = _as_list(reply_to)
    if configuration_set:
        kwargs["ConfigurationSetName"] = configuration_set
    return get_ses_client().send_email(**kwargs)["MessageId"]


def send_templated_email(
    source: str,
    to: Union[str, list[str]],
    template: str,
    template_data: dict[str, Any],
    cc: Union[str, list[str], None] = None,
    bcc: Union[str, list[str], None] = None,
    reply_to: Union[str, list[str], None] = None,
) -> str:
    """Sends an email built from a stored SES template and returns its MessageId.

    template_data fills the {{placeholders}} in the template and is sent as JSON.
    """
    kwargs: dict[str, Any] = {
        "Source": source,
        "Destination": _destination(to, cc, bcc),
        "Template": template,
        "TemplateData": json.dumps(template_data),
    }
    if reply_to:
        kwargs["ReplyToAddresses"] = _as_list(reply_to)
    return get_ses_client().send_templated_email(**kwargs)["MessageId"]


def send_raw_email(
    raw_message: bytes,
    source: Union[str, None] = None,
    destinations: Union[list[str], None] = None,
) -> str:
    """Sends a complete MIME message (for attachments or custom headers) and returns its MessageId.

    source and destinations are optional; SES reads them from the message headers when omitted.
    """
    kwargs: dict[str, Any] = {"RawMessage": {"Data": raw_message}}
    if source:
        kwargs["Source"] = source
    if destinations:
        kwargs["Destinations"] = destinations
    return get_ses_client().send_raw_email(**kwargs)["MessageId"]
