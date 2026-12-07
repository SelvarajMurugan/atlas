@RestController
class AuthController {
  private final AuthService authService;
  @PostMapping("/api/auth/signin")
  public LoginResponse signIn(LoginRequest request) {
    return authService.signIn(request);
  }
}
