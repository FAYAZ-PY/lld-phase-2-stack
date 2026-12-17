Feature: Reorder product backlog items
  As a product owner
  I want to set the positions of backlog items in a project
  So that the team can maintain the intended order of work

  Scenario: Persist positions for work items in the specified project
    Given a project and a map of work-item IDs to positions
    When the backlog is reordered
    Then each matching work item in that project receives its specified position
    And the changes are committed

  Scenario: Do not update an item belonging to another project
    Given a position map contains an item that does not belong to the requested project
    When the backlog is reordered
    Then that item's position is not changed

  Scenario: Accept an empty position map
    Given the requested position map is empty
    When the backlog is reordered
    Then no work-item positions are changed
    And the transaction completes successfully
