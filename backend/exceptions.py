"""Application (Service Layer) exceptions.

The DAO layer raises storage-agnostic *data* exceptions (see
``dao/exceptions.py``). The Service Layer translates business-rule failures
into these *application* exceptions, which carry the HTTP status the web layer
should return. Keeping the status on the exception means routes stay thin: they
never map error types to status codes themselves.

Error responses only ever contain the human-readable message, so no internal
database detail or secret leaks out.
"""


class AppError(Exception):
    """Base class for every application-level error."""

    status_code: int = 500
    default_message: str = "application error"

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.default_message)


class AuthenticationError(AppError):
    """The caller is not authenticated (missing/invalid/expired credentials)."""

    status_code = 401
    default_message = "authentication failed"


class PermissionDeniedError(AppError):
    """The caller is authenticated but not allowed to perform the action."""

    status_code = 403
    default_message = "permission denied"


class NotFoundError(AppError):
    """A requested resource does not exist."""

    status_code = 404
    default_message = "resource not found"


class ConflictError(AppError):
    """The request conflicts with the current state (e.g. duplicate record)."""

    status_code = 409
    default_message = "resource conflict"


class BusinessRuleError(AppError):
    """A fantasy-league / domain rule was violated by the request."""

    status_code = 400
    default_message = "business rule violated"


# --- Specific, meaningful failures -----------------------------------------

class UserNotFoundError(NotFoundError):
    default_message = "user not found"


class PlayerNotFoundError(NotFoundError):
    default_message = "player not found"


class MatchNotFoundError(NotFoundError):
    default_message = "match not found"


class TeamNotFoundError(NotFoundError):
    default_message = "fantasy team not found"


class EmailAlreadyRegisteredError(ConflictError):
    default_message = "email is already registered"


class DuplicatePlayerError(ConflictError):
    default_message = "player is already in the team"


class UnauthorizedTeamAccessError(PermissionDeniedError):
    default_message = "you do not have access to this fantasy team"


class InvalidMatchStatusError(BusinessRuleError):
    default_message = "match is not open for fantasy team selection"


class MaximumPlayersError(BusinessRuleError):
    default_message = "the fantasy team already has the maximum number of players"


class BudgetExceededError(BusinessRuleError):
    default_message = "the fantasy budget would be exceeded"


class InvalidRoleCompositionError(BusinessRuleError):
    default_message = "the role composition is invalid"


class CaptainNotInTeamError(BusinessRuleError):
    default_message = "the captain must be one of the selected players"


class ViceCaptainNotInTeamError(BusinessRuleError):
    default_message = "the vice-captain must be one of the selected players"


class CaptainViceCaptainConflictError(BusinessRuleError):
    default_message = "the captain and vice-captain must be different players"


class IncompleteTeamError(BusinessRuleError):
    default_message = "the fantasy team is incomplete"


# --- AI / prediction failures (Phase 5) ------------------------------------

class InsufficientHistoryError(BusinessRuleError):
    """A prediction was requested but the player has too little history."""

    default_message = "insufficient historical data to make a prediction"


class ModelUnavailableError(AppError):
    """The prediction model has not been trained / cannot be loaded."""

    status_code = 503
    default_message = "the prediction model is unavailable"


class PredictionNotFoundError(NotFoundError):
    default_message = "prediction not found"


class PredictionFailedError(AppError):
    """The model ran but a prediction could not be produced or stored."""

    status_code = 500
    default_message = "the prediction could not be generated"


# --- AI team recommendation failures (Phase 6) -----------------------------

class InsufficientPlayersError(BusinessRuleError):
    """There are not enough eligible players to build a valid fantasy team."""

    default_message = "there are not enough eligible players to recommend a team"


class RecommendationFailedError(AppError):
    """An internally-generated recommendation did not pass team validation."""

    status_code = 500
    default_message = "the team recommendation could not be generated"
