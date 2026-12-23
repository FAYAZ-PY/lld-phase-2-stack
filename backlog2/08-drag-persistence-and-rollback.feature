Feature: Persist board moves with optimistic updates and rollback
  As a team member moving a work item
  I want the board to respond immediately and recover when persistence fails
  So that local and peer board state eventually match the saved work item

  Implementation target: src/components/ScrumBoard.tsx

  Scenario: Apply a drag optimistically before the REST request completes
    Given a work item is dragged to a different column
    When the drag operation ends with a destination
    Then the local board immediately moves the item to the destination status and position
    And the board sends a WORK_ITEM_MOVED event to connected peers
    And the client sends a PATCH request for the work item status

  Scenario: Do not persist a drag with no destination
    Given a work item is being dragged
    When the drag ends without a destination
    Then the board state remains unchanged
    And no move event or PATCH request is sent

  Scenario: Do not persist a drag that does not change location
    Given a work item is being dragged
    When the drag ends in the same column and at the same position
    Then the board state remains unchanged
    And no move event or PATCH request is sent

  Scenario: Roll back local state when the REST update fails
    Given a work item has been moved optimistically
    When the PATCH request fails
    Then the item returns to its previous status and position
    And the user is informed that the update failed and was reverted

  Scenario: Broadcast a corrective event after a failed persistence request
    Given peers received an optimistic WORK_ITEM_MOVED event
    When the PATCH request fails
    Then the client broadcasts a corrective movement event
    And the corrective event restores the previous status and position for peers

  Scenario: Authenticate the REST status update
    Given a work item is moved on the board
    When the client sends the status PATCH request
    Then the request includes the access token as a Bearer authorization header
