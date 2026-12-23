Feature: Authentication and role authorization
  As a user of the Scrum work-item system
  I want credentials and role permissions to be validated consistently
  So that authenticated access is based on verified identity and required roles

  Scenario: Hash a password using bcrypt
    Given a plaintext password
    When the authentication service hashes it
    Then it returns a bcrypt password hash
    And the returned value is not the plaintext password

  Scenario: Verify a password against its hash
    Given a password and its bcrypt hash
    When the authentication service verifies the password
    Then it returns true for the matching password
    And it returns false for a non-matching password

  Scenario: Authenticate a user with valid credentials
    Given a user exists with the supplied email and a matching password hash
    When the authentication service authenticates the credentials
    Then it returns the user

  Scenario: Authenticate a user with invalid credentials
    Given no user exists for the supplied email or the password does not match
    When the authentication service authenticates the credentials
    Then it returns no user

  Scenario: Issue a signed access token
    Given a user ID and role
    When an access token is created
    Then the token is signed using HS256
    And it contains the user ID as "sub" and the role as "role"
    And it expires 480 minutes after issuance

  Scenario: Permit an operation when the user's role is required
    Given the user's role is in the operation's required roles
    When role authorization is validated
    Then authorization succeeds without raising an exception

  Scenario: Deny an operation when the user's role is not required
    Given the user's role is not in the operation's required roles
    When role authorization is validated
    Then a PermissionDeniedException is raised
    And it identifies the required roles and operation
