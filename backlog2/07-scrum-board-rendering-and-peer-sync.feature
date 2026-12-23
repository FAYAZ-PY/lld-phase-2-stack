Feature: Render the Scrum board and apply peer updates
  As a project team member
  I want a drag-and-drop board that reflects live changes from teammates
  So that everyone sees the same project work-item state

  Implementation target: src/components/ScrumBoard.tsx

  Scenario: Render work items in their workflow columns
    Given the board is initialized with work items
    When the Scrum board is rendered
    Then it displays To Do, In Progress, In Review, and Done columns
    And each work item appears in the column matching its status
    And each card displays its ticket key and title
    And story points are displayed when present

  Scenario: Allow a user to drag a card between columns
    Given a work item is displayed on the board
    When the user drags its card to another workflow column
    Then the board reports the source and destination columns and positions

  Scenario: Apply a peer work-item movement event
    Given the board contains the work item identified by an incoming event
    When a WORK_ITEM_MOVED event is received from another user
    Then the item's status is updated to the event's new status
    And the item is placed at the event's new position

  Scenario: Ignore a peer movement for an item not present on the board
    Given the board does not contain the work item identified by an incoming event
    When a WORK_ITEM_MOVED event is received
    Then no unrelated work item is changed

  Scenario: Show the real-time connection status
    Given the board's WebSocket connection has a status
    When the board is rendered
    Then it displays the current real-time sync status
    And the status indicator distinguishes connected, reconnecting, and other states
