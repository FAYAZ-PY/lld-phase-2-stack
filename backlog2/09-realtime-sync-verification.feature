Feature: Verify end-to-end real-time board synchronization
  As the engineering team
  I want automated checks for connection security, room isolation, and update latency
  So that phase-3 collaboration behavior meets the low-level design requirements

  Implementation targets: backend WebSocket tests and Scrum board integration tests

  Scenario: Reject an unauthorized WebSocket handshake
    Given a client connects with an invalid JWT
    When the server processes the WebSocket handshake
    Then the connection is rejected with policy violation code 1008

  Scenario: Synchronize a movement only with clients viewing the same project
    Given two clients are connected to one project's board
    And another client is connected to a different project's board
    When a work item movement is sent from the first project
    Then the second client on that project receives the movement
    And the client on the other project does not receive it

  Scenario: Meet the peer board update latency target
    Given two authenticated clients are viewing the same project board
    When one client moves a work item and its update is broadcast
    Then the peer board reflects the movement in under 100 milliseconds

  Scenario: Meet the end-to-end synchronization latency target
    Given a user moves a work item on a connected project board
    When the event is propagated to collaborators
    Then the movement is reflected on peer boards in under 200 milliseconds

  Scenario: Apply the local optimistic update within one display frame
    Given a user drags a work item to a new board location
    When the drag operation completes
    Then the local board reflects the move in under 16 milliseconds
