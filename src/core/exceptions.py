"""Custom exceptions for JPAIS-IJC Judicial Transparency."""


class TransparencyError(Exception):
    """Base exception for judicial transparency operations."""


class PrivacyGateError(TransparencyError):
    """Raised when automated privacy or neutrality checks fail."""


class PublicationGateError(TransparencyError):
    """Raised when a publication transition violates governance rules."""


class ProvenanceError(TransparencyError):
    """Raised when source provenance, hash, or reference validation fails."""


class DuplicatePublicationError(TransparencyError):
    """Raised when a duplicate publication or source record is detected."""


class CorrectionWorkflowError(TransparencyError):
    """Raised on invalid correction or withdrawal state transitions."""


class ExportValidationError(TransparencyError):
    """Raised when an export fails governance or provenance checks."""
