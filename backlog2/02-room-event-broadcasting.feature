Feature: Broadcast events to project room members
  As the real-time sync service
  I want to broadcast board events to connected clients in a project room
  So that collaborators receive updates without receiving other projects' events

  Implementation target: app/websocket/manager.py

  Scenario: Broadcast a JSON event to all clients in a project room
    Given multiple WebSocket clients are connected to a project room
    When an event is broadcast to that project
    Then each connected client receives the event as JSON text

  Scenario: Exclude the originating socket from a broadcast
    Given a client sends an event from its WebSocket
    When the event is broadcast with that socket as the sender
    Then every other client in the project room receives the event
    And the originating socket does not receive a duplicate

  Scenario: Do not broadcast across project rooms
    Given clients are connected to different project rooms
    When an event is broadcast to one project
    Then only clients in that project's room receive the event

  Scenario: Complete a broadcast when no clients are connected
    Given no clients are registered in the target project room
    When an event is broadcast to that project
    Then the broadcast completes without sending to a socket

  Scenario: Remove a socket that fails during broadcast
    Given a client socket in the project room cannot receive messages
    When an event is broadcast to the room
    Then the failed socket is removed from the room
    And healthy sockets still receive the event

  Scenario: Remove an empty room after its final socket fails
    Given the only socket in a project room cannot receive messages
    When an event is broadcast to the room
    Then the failed socket and the now-empty room are removed
