package com.samsung.atlas;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.oauth2.core.*;
import org.springframework.security.oauth2.jwt.*;
import org.springframework.security.web.SecurityFilterChain;
@Configuration
public class SecurityConfig {
 @Bean SecurityFilterChain chain(HttpSecurity http,@Value("${atlas.mode}") String mode,@Value("${atlas.oidc-issuer}") String issuer,@Value("${atlas.oidc-audience}") String audience)throws Exception{
  if(!mode.equals("demo")&&!mode.equals("enterprise"))throw new IllegalStateException("Invalid Atlas mode");
  http.csrf(c->c.disable()).sessionManagement(s->s.sessionCreationPolicy(SessionCreationPolicy.STATELESS));
  http.headers(h->h.contentSecurityPolicy(c->c.policyDirectives("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'")));
  if(mode.equals("demo")){
   // Only synthetic data; Compose binds the public port to 127.0.0.1.
   http.authorizeHttpRequests(a->a.anyRequest().permitAll());
  }else{
   if(issuer.isBlank()||audience.isBlank()||!issuer.startsWith("https://"))throw new IllegalStateException("Enterprise requires HTTPS issuer and audience");
   NimbusJwtDecoder decoder=JwtDecoders.fromIssuerLocation(issuer);
   OAuth2TokenValidator<Jwt> aud=jwt->jwt.getAudience()!=null&&jwt.getAudience().contains(audience)?OAuth2TokenValidatorResult.success():OAuth2TokenValidatorResult.failure(new OAuth2Error("invalid_token","Invalid audience",null));
   decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(JwtValidators.createDefaultWithIssuer(issuer),aud));
   http.authorizeHttpRequests(a->a.requestMatchers("/","/index.html","/assets/**","/actuator/health","/favicon.ico").permitAll().anyRequest().authenticated());
   http.oauth2ResourceServer(o->o.jwt(j->j.decoder(decoder)));
  }
  return http.build();
 }
}
