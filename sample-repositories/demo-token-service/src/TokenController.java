@RestController
class TokenController {
  private final TokenService tokenService;
  @PostMapping("/internal/token")
  public Token issue(Account account) {
    return tokenService.issue(account);
  }
}
