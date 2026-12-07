@RestController
class IdentityController {
  private final IdentityService identityService;
  @PostMapping("/internal/authenticate")
  public LoginResponse authenticate(LoginRequest request) {
    return identityService.authenticate(request);
  }
}
