"""Connector handlers."""

from __future__ import annotations

from .dropbox import DropboxHandler
from .google_drive import GoogleDriveHandler
from .microsoft import MicrosoftHandler
from .notion import NotionHandler


def get_handler(connector_type: str):
    if connector_type == "google_drive":
        return GoogleDriveHandler
    elif connector_type == "notion":
        return NotionHandler
    elif connector_type == "dropbox":
        return DropboxHandler
    elif connector_type in ["onedrive", "sharepoint"]:
        return MicrosoftHandler
    else:
        return None
