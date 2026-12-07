class IdentityService {
  private final AccountRepository accountRepository;
  private final TokenClient tokenClient;
  private final AuthEventProducer authEventProducer;
  private final LoginResponseFactory response;
  public LoginResponse authenticate(LoginRequest request) {
    Account account = accountRepository.findByIdentifier(request.identifier());
    if (!account.valid()) {
      return response.invalidCredentials();
    }
    if (account.requiresMfa()) {
      return response.challengeRequired();
    }
    Token token = tokenClient.issue(account);
    authEventProducer.publish(account);
    return response.success(token);
  }
}
