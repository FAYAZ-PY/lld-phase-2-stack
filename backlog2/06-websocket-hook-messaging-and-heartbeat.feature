Feature: Send and receive WebSocket messages through the React hook
  As a Scrum board component
  I want a typed message interface and periodic heartbeat
  So that board events are exchanged reliably through the active connection

  Implementation target: src/hooks/useWebSocket.ts

  Scenario: Send a message through an open socket
    Given the hook has an open WebSocket for a project
    When the component sends an event and payload
    Then the hook sends a JSON message containing the event, project ID, and payload

  Scenario: Do not send through a socket that is not open
    Given the WebSocket is connecting, closed, or unavailable
    When the component attempts to send an event
    Then no message is sent on the socket
    And the send failure is reported

  Scenario: Send heartbeat pings every 30 seconds while connected
    Given the hook is active
    When a 30-second heartbeat interval elapses
    Then it sends a PING only if the WebSocket is open

  Scenario: Ignore heartbeat pong messages
    Given the hook receives a PONG event
    When the incoming event is processed
    Then the message callback is not invoked

  Scenario: Deliver a valid incoming event to the message callback
    Given the hook has a registered message callback
    When it receives valid JSON for a non-PONG event
    Then the parsed message is passed to the callback

  Scenario: Report malformed incoming messages without invoking the callback
    Given the hook has a registered message callback
    When it receives data that cannot be parsed as JSON
    Then the parse failure is reported
    And the callback is not invoked
