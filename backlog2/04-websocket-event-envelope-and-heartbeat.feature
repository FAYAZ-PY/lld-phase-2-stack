Feature: Exchange board events and heartbeat messages over WebSocket
  As a connected board client
  I want to exchange structured events and heartbeat messages
  So that real-time updates are relayed and idle connections remain active

  Implementation target: app/routers/websocket_router.py

  Scenario: Relay a client event to other sockets in the same project
    Given an authenticated client is connected to a project board
    And another client is connected to the same project
    When the first client sends a valid JSON event envelope
    Then the other client receives that event
    And the originating client does not receive a duplicate

  Scenario: Respond to a heartbeat ping
    Given an authenticated client has an open WebSocket connection
    When the client sends a PING event
    Then the server responds to that client with a PONG event
    And the PING is not broadcast to other clients

  Scenario: Report malformed JSON to the sending client
    Given an authenticated client has an open WebSocket connection
    When the client sends text that is not valid JSON
    Then the server responds with an ERROR_EVENT
    And the error payload explains that the JSON format is invalid
    And the connection remains available for subsequent messages

  Scenario: Include the required fields in a work-item movement event
    Given a client moves a work item to another board column
    When it sends a WORK_ITEM_MOVED event
    Then the event identifies the project
    And its payload contains the work-item ID, previous status, new status, new position, and updating user

  Scenario: Include the required fields in a work-item update event
    Given a work item's attributes are changed
    When the server broadcasts a WORK_ITEM_UPDATED event
    Then its payload contains the work-item ID, updated fields, updating user, and timestamp

  Scenario: Include the created item and sprint context in a creation event
    Given a new work item is added to a board
    When the server broadcasts a WORK_ITEM_CREATED event
    Then its payload contains the work item, sprint ID, and creating user
