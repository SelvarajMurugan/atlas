class LoginResponseFactory {
  public LoginResponse invalidCredentials() {
    return LoginResponse.error("DEMO_INVALID");
  }
  public LoginResponse challengeRequired() {
    return LoginResponse.challenge("DEMO_MFA");
  }
  public LoginResponse success(Token token) {
    return LoginResponse.ok(token);
  }
}
