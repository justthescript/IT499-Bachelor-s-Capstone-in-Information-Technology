"""
Application constants and Pawlytics status mappings.
"""

from enum import Enum
from typing import Set


class ApplicationType(str, Enum):
    """Application types from Pawlytics."""

    FOSTER = "FOSTER"
    ADOPTION = "ADOPTION"
    UNKNOWN = "Unknown"


class PawlyticsStatus(str, Enum):
    """Pawlytics application statuses that should be synced."""

    CONTACTED = "CONTACTED"
    NEW = "NEW"
    PENDING_REFERENCE_OR_VET = "PENDING_REFERENCE_OR_VET"
    IN_PROGRESS = "IN_PROGRESS"
    APPROVED = "APPROVED"
    PENDING_MEET_AND_GREET = "PENDING_MEET_AND_GREET"
    REVIEWED = "REVIEWED"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    PENDING = "PENDING"
    APPROVED_NO_MATCH = "APPROVED_NO_MATCH"


# Set of allowed statuses for quick lookup
ALLOWED_PAWLYTICS_STATUSES: Set[str] = {s.value for s in PawlyticsStatus}

# Statuses that indicate a closed/completed application (not to be actively processed)
CLOSED_PAWLYTICS_STATUSES: Set[str] = {
    "REJECTED",
    "DENIED",
    "WITHDRAWN",
    "CANCELLED",
    "COMPLETED",
    "ADOPTED",
    "PLACED",
}

# Display names for application types in UI
APPLICATION_TYPE_DISPLAY_NAMES = {
    ApplicationType.FOSTER.value: "Foster",
    ApplicationType.ADOPTION.value: "Adopter",
    ApplicationType.UNKNOWN.value: "Unknown",
}
