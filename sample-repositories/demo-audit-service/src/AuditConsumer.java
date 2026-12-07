class AuditConsumer {
  private final AuditService auditService;
  @KafkaListener(topics = "demo.auth.completed")
  public void onEvent(DemoAuthEvent event) {
    auditService.record(event);
  }
}
