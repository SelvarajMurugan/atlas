// Supplemental synthetic DTO / mapper examples. No verified invocation by Sign In.
record WebRequest(String email, String password) {}
record LoginRequest(String identifier, String credential, String clientType) {}
record LoginResponse(String status, String nextAction) {}
class RequestMapper {
  LoginRequest map(WebRequest request) {
    return new LoginRequest(request.email(), request.password(), "WEB");
  }
}
