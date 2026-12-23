Feature: Project-scoped WebSocket connection rooms
  As the real-time sync service
  I want to register and remove WebSocket clients in project rooms
  So that board events are isolated to connected members of the same project

  Implementation target: app/websocket/manager.py

  Scenario: Accept and register a client in its project room
    Given a WebSocket client requests a connection for a project
    When the connection manager connects the client
    Then the WebSocket is accepted
    And the client is registered in the room keyed by that project ID

  Scenario: Keep project rooms isolated
    Given WebSocket clients are connected to two different project rooms
    When either project room is inspected for its active clients
    Then it contains only clients connected to that project

  Scenario: Register multiple clients in one project room
    Given one client is already connected to a project room
    When another client connects to the same project
    Then both clients are registered in that room

  Scenario: Remove a disconnected client from its room
    Given a WebSocket client is registered in a project room
    When the client disconnects
    Then the client is removed from the room

  Scenario: Remove an empty project room
    Given the last WebSocket client in a project room disconnects
    When the connection is removed
    Then the empty room is removed from the room registry

  Scenario: Safely handle repeated disconnect cleanup
    Given a WebSocket client is no longer registered in its project room
    When disconnect cleanup is requested again
    Then the room registry remains consistent

  Scenario: Protect room registry changes during concurrent operations
    Given clients are connecting to and disconnecting from project rooms concurrently
    When the room registry is updated
    Then room membership remains consistent without concurrent mutation errors
