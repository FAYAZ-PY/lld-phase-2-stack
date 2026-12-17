Feature: Create work items
  As a project team member
  I want to create a work item in a project
  So that planned work can be identified, tracked, and related to parent work

  Scenario: Generate a project ticket key for a new work item
    Given the project exists and currently has N work items
    When a work item is created for that project
    Then its ticket key is the project key followed by "-" and N plus 1
    And the item is persisted with the supplied work-item fields
    And the reporter is the current user

  Scenario: Create an item with an existing parent
    Given the requested parent work item exists
    When a work item is created with that parent ID
    Then the new work item references the parent

  Scenario: Reject creation when the requested parent does not exist
    Given the requested parent work item does not exist
    When a work item is created with that parent ID
    Then a WorkItemNotFoundException is raised with the requested parent ID

  Scenario: Reject creation when the project does not exist
    Given the requested project does not exist
    When a work item is created for that project
    Then a ScrumDomainException is raised identifying the missing project

  Scenario: Persist and return the created work item
    Given a valid create request for an existing project
    When the service creates the work item
    Then the database transaction is committed
    And the created item is refreshed and returned
