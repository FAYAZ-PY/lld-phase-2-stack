Feature: Work-item API service integration
  As an API client
  I want work-item endpoints to delegate domain behavior to services
  So that HTTP handling remains thin and service rules are applied consistently

  Scenario: Create a work item through the project endpoint
    Given a valid work-item create request and project ID
    When the client submits the create request
    Then the route passes the request, database session, project ID, and current user ID to WorkItemService
    And the endpoint returns the created item with status 201

  Scenario: Transition a work item through the project endpoint
    Given a valid work-item status update and item ID
    When the client submits the status update
    Then the route passes the item ID, target status, database session, and current user ID to WorkItemService
    And the endpoint returns the updated work item

  Scenario: Register domain exception handlers with the FastAPI application
    Given the FastAPI application is initialized
    When application error handlers are registered
    Then domain exceptions are translated into the documented JSON error responses

  Scenario: Keep HTTP concerns out of domain services
    Given a service operation violates a domain rule
    When the service reports the violation
    Then it raises a domain exception rather than an HTTPException
    And the API exception handler translates that exception into an HTTP response

  Scenario: Use an injected asynchronous database session
    Given a work-item endpoint is invoked
    When its service operation runs
    Then the request-scoped AsyncSession is passed to the service
