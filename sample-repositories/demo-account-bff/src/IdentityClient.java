@FeignClient(name = "identity")
interface IdentityClient {
  @PostMapping("/internal/authenticate")
  LoginResponse authenticate(LoginRequest request);
}
