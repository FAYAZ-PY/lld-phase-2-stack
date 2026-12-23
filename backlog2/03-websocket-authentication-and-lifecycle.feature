Feature: Authenticate and manage project board WebSocket sessions
  As an authenticated team member
  I want to connect to my project board using my access token
  So that only users with a valid identity can join real-time collaboration

  Implementation target: app/routers/websocket_router.py

  Scenario: Accept a connection with a valid JWT containing a subject
    Given a client requests the project board WebSocket with a valid JWT
    And the JWT contains a user subject
    When the server authenticates the handshake
    Then the connection is accepted
    And the socket is registered in the requested project's room

  Scenario: Reject a connection with an invalid or expired JWT
    Given a client requests the project board WebSocket with an invalid or expired JWT
    When the server authenticates the handshake
    Then the WebSocket is closed with policy violation code 1008
    And the socket is not registered in a project room

  Scenario: Reject a JWT that does not contain a user subject
    Given a client requests the project board WebSocket with a JWT that has no subject
    When the server authenticates the handshake
    Then the WebSocket is closed with policy violation code 1008
    And the socket is not registered in a project room

  Scenario: Require the token query parameter
    Given a client requests the project board WebSocket without a token query parameter
    When the server handles the handshake
    Then the connection is not accepted

  Scenario: Notify other room members when a user joins
    Given a valid user connects to a project board
    And other clients are already connected to that project
    When the new connection is registered
    Then the other clients receive a USER_JOINED_BOARD event
    And the event identifies the joining user
    And the joining socket does not receive its own notification

  Scenario: Clean up and notify the room when a user disconnects
    Given an authenticated user is connected to a project board
    And other clients are connected to that project
    When the user's WebSocket disconnects
    Then the socket is removed from the project room
    And the other clients receive a USER_LEFT_BOARD event identifying that user
