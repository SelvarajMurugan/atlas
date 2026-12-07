@FeignClient(name = "token")
interface TokenClient {
  @PostMapping("/internal/token")
  Token issue(Account account);
}
