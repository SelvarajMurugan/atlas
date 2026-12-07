class AuthService {
  private final IdentityClient identityClient;
  public LoginResponse signIn(LoginRequest request) {
    return identityClient.authenticate(request);
  }
}
