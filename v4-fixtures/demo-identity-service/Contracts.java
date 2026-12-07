// Synthetic DTO shape hints; not runtime payloads.
record LoginRequest(String identifier, String credential, String clientType) {}
record LoginResponse(String status, String nextAction) {}
interface Policy { void validate(String value); void validate(int value); }
class DemoPolicy implements Policy {
  public void validate(String value) {}
  public void validate(int value) {}
}
class PolicyCaller {
  private Policy policy;
  void check() { policy.validate("demo"); }
  void checkUnknown(Object value) { policy.validate(value); }
}
@WebServlet("/legacy/account")
class LegacyAccountServlet {
  void doPost(HttpServletRequest req, HttpServletResponse res) {}
}
