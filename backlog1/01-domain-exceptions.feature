Feature: Domain exceptions and API error translation
  As a developer
  I want services to report typed domain errors and the API to translate them consistently
  So that business rules stay independent of HTTP and clients receive predictable errors

  Scenario: Represent a domain error with a message and details
    Given a service detects a domain rule violation
    When it raises a ScrumDomainException with a message and optional details
    Then the exception exposes the message and details
    And missing details are represented as an empty object

  Scenario: Translate a missing work item into a not-found response
    Given a request causes a WorkItemNotFoundException
    When the registered FastAPI exception handler processes it
    Then the response status is 404
    And the response contains error "NOT_FOUND", the exception message, and its details

  Scenario: Translate an invalid workflow transition
    Given a request causes an InvalidStateTransitionException
    When the registered FastAPI exception handler processes it
    Then the response status is 400
    And the response contains error "INVALID_STATE_TRANSITION", the exception message, and its details

  Scenario: Translate a sprint lifecycle conflict
    Given a request causes a SprintStateConflictException
    When the registered FastAPI exception handler processes it
    Then the response status is 409
    And the response contains error "SPRINT_STATE_CONFLICT", the exception message, and its details

  Scenario: Translate a permission denial
    Given a request causes a PermissionDeniedException
    When the registered FastAPI exception handler processes it
    Then the response status is 403
    And the response contains error "PERMISSION_DENIED", the exception message, and its details

  Scenario: Translate any other domain exception consistently
    Given a request causes a ScrumDomainException not handled by a more specific handler
    When the registered FastAPI exception handler processes it
    Then the response status is 400
    And the response contains error "DOMAIN_ERROR", the exception message, and its details
