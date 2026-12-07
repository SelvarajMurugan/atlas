package com.samsung.atlas;
import javax.sql.DataSource;
import org.springframework.context.annotation.*;
import org.springframework.jdbc.support.JdbcTransactionManager;
import org.springframework.transaction.PlatformTransactionManager;
@Configuration public class TransactionConfig {
 @Bean("atlasSqlTransactionManager") @Primary PlatformTransactionManager atlasSqlTransactionManager(DataSource ds){return new JdbcTransactionManager(ds);}
}
