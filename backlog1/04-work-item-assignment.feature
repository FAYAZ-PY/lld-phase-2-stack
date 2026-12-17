Feature: Assign work items
  As a team member
  I want to assign or unassign a work item
  So that responsibility for the work is visible to the team

  Scenario: Assign an existing work item to a user
    Given the work item exists
    When the service assigns a user ID to it
    Then the work item's assignee ID is updated
    And the transaction is committed
    And the refreshed work item is returned

  Scenario: Unassign an existing work item
    Given the work item exists and has an assignee
    When the service assigns a null assignee ID
    Then the work item's assignee ID is cleared
    And the transaction is committed
    And the refreshed work item is returned

  Scenario: Report a missing work item during assignment
    Given the requested work item does not exist
    When an assignment change is requested
    Then a WorkItemNotFoundException is raised with the item ID
