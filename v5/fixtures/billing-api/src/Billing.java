@RestController
@RequestMapping("/billing")
class Billing {
    @PostMapping("/invoice")
    void invoice() { }
}
