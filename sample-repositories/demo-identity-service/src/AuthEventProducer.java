class AuthEventProducer {
  private final KafkaTemplate kafka;
  public void publish(Account account) {
    kafka.send("demo.auth.completed", new DemoAuthEvent());
  }
}
