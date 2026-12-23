Feature: Manage the WebSocket connection lifecycle in React
  As a Scrum board component
  I want a reusable hook to manage its project WebSocket connection
  So that the board can recover from dropped connections and clean up on unmount

  Implementation target: src/hooks/useWebSocket.ts

  Scenario: Connect when the hook has a project ID and token
    Given the hook is initialized with a project ID and access token
    When the connection lifecycle starts
    Then it opens a WebSocket to that project's board endpoint
    And the access token is sent as the token query parameter
    And the connection status becomes CONNECTING

  Scenario: Stay disconnected when connection credentials are unavailable
    Given the hook has no project ID or no access token
    When the connection lifecycle starts
    Then it does not open a WebSocket connection

  Scenario: Mark the connection as connected after the handshake opens
    Given the hook has an active connection attempt
    When the WebSocket opens
    Then the connection status becomes CONNECTED
    And the reconnect attempt counter is reset

  Scenario: Reconnect after an unexpected connection drop
    Given the WebSocket closes with a code other than 1000
    And the maximum reconnect attempts have not been reached
    When the close event is handled
    Then the connection status becomes RECONNECTING
    And a reconnect is scheduled with exponential backoff starting at 1 second
    And the delay does not exceed 30 seconds

  Scenario: Stop reconnecting after the configured attempt limit
    Given the WebSocket closes unexpectedly
    And the maximum reconnect attempts have been reached
    When the close event is handled
    Then no further reconnect is scheduled
    And the connection status becomes CLOSED

  Scenario: Do not reconnect after a normal close
    Given the WebSocket closes with code 1000
    When the close event is handled
    Then no reconnect is scheduled
    And the connection status becomes CLOSED

  Scenario: Clean up timers and close the socket when the hook unmounts
    Given the hook has an open socket or a scheduled reconnect
    When its owning component unmounts
    Then the heartbeat interval and reconnect timeout are cleared
    And the socket is closed with code 1000
