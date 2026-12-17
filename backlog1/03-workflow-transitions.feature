Feature: Work-item workflow transitions
  As a team member
  I want work-item status changes to follow the Scrum workflow
  So that items cannot move through invalid states or finish before their child tasks

  Scenario Outline: Allow a defined state transition
    Given the work item is in "<current>"
    When its status is changed to "<target>"
    Then the transition is accepted

    Examples:
      | current     | target      |
      | TO_DO       | IN_PROGRESS |
      | TO_DO       | DONE        |
      | IN_PROGRESS | TO_DO       |
      | IN_PROGRESS | REVIEW      |
      | IN_PROGRESS | DONE        |
      | REVIEW      | IN_PROGRESS |
      | REVIEW      | DONE        |
      | DONE        | IN_PROGRESS |

  Scenario Outline: Reject a transition not defined for the current state
    Given the work item is in "<current>"
    When its status is changed to "<target>"
    Then an InvalidStateTransitionException is raised
    And the exception identifies the current status and target status

    Examples:
      | current | target  |
      | TO_DO   | REVIEW  |
      | REVIEW  | TO_DO   |
      | DONE    | TO_DO   |
      | DONE    | REVIEW  |

  Scenario: Reject a transition from an unrecognized current status
    Given the work item has an unrecognized current status
    When the workflow state is requested for that status
    Then an InvalidStateTransitionException is raised
    And the exception identifies the unrecognized status

  Scenario: Prevent completion while any child item is incomplete
    Given the work item has at least one child whose status is not "DONE"
    When the work item is transitioned to "DONE"
    Then an InvalidStateTransitionException is raised
    And the exception explains that child items remain incomplete

  Scenario: Allow completion when all child items are done
    Given every child item is in status "DONE"
    When the parent work item is transitioned to "DONE"
    Then the transition is accepted

  Scenario: Load the item and child statuses before applying a transition
    Given the work item exists
    When its status transition is requested
    Then the service loads the statuses of its child items
    And validates the transition before updating the item
    And commits and refreshes the item after a valid transition

  Scenario: Report a missing work item during transition
    Given the requested work item does not exist
    When its status transition is requested
    Then a WorkItemNotFoundException is raised with the item ID
