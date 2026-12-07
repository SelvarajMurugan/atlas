interface AccountRepository extends JpaRepository<Account, Long> {
  Account findByIdentifier(String identifier);
}
