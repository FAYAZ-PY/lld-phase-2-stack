Feature: Sprint lifecycle
  As a product owner
  I want to create, start, and complete project sprints
  So that iteration boundaries and unfinished work are managed consistently

  Scenario: Create a planned sprint
    Given a sprint create request contains its name, goal, and dates
    When a sprint is created for a project
    Then the sprint is saved with status "PLANNED"
    And the transaction is committed
    And the refreshed sprint is returned

  Scenario: Start a planned sprint when no other project sprint is active
    Given the target sprint exists with status "PLANNED"
    And the project has no sprint with status "ACTIVE"
    When the sprint is started
    Then its status becomes "ACTIVE"
    And the transaction is committed
    And the refreshed sprint is returned

  Scenario: Enforce one active sprint per project
    Given the project already has a sprint with status "ACTIVE"
    When another sprint is started
    Then a SprintStateConflictException is raised
    And its message explains that another sprint is active

  Scenario: Only start a planned sprint
    Given the target sprint exists with a status other than "PLANNED"
    And the project has no active sprint
    When the sprint is started
    Then a SprintStateConflictException is raised
    And its message identifies the current status

  Scenario: Complete an active sprint and return unfinished work to the backlog
    Given the sprint is "ACTIVE"
    And it contains work items that are not "DONE"
    When the sprint is completed without a target sprint
    Then all of those unfinished items have no sprint assigned
    And the sprint status becomes "COMPLETED"
    And the changes are committed

  Scenario: Complete an active sprint and roll unfinished work into a target sprint
    Given the sprint is "ACTIVE"
    And it contains work items that are not "DONE"
    When the sprint is completed with a target sprint ID
    Then all of those unfinished items are assigned to the target sprint
    And the sprint status becomes "COMPLETED"
    And the changes are committed

  Scenario: Keep completed work in its original sprint during rollover
    Given the sprint is "ACTIVE"
    And it contains work items with status "DONE"
    When the sprint is completed with or without a target sprint
    Then the completed items remain assigned to the original sprint

  Scenario: Reject completion of a sprint that is not active
    Given the sprint does not exist or is not "ACTIVE"
    When sprint completion is requested
    Then a SprintStateConflictException is raised
    And its message explains that only active sprints can be completed
