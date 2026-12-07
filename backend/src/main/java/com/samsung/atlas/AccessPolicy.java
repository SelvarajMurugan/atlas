package com.samsung.atlas;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ResponseStatusException;
import java.nio.file.*;
import java.util.*;
@Component
public class AccessPolicy {
 private final boolean demo;private final Map<String,Set<String>> grants;
 public AccessPolicy(@Value("${atlas.mode}")String mode,@Value("${atlas.repo-grants-file}")String grantsFile,ObjectMapper mapper)throws Exception{
  demo=mode.equals("demo");
  if(demo){grants=Map.of();}else{
   if(grantsFile.isBlank())throw new IllegalStateException("Enterprise requires repository grant file");
   grants=Map.copyOf(mapper.readValue(Files.readString(Path.of(grantsFile)),new TypeReference<Map<String,Set<String>>>(){}));
  }
 }
 public boolean demo(){return demo;}
 public String actor(Authentication auth){return demo?"local-demo":auth.getName();}
 public void admin(Authentication auth){if(!demo&&(auth==null||auth.getAuthorities().stream().noneMatch(a->a.getAuthority().equals("SCOPE_atlas.admin"))))deny();}
 public void syntheticScanOnly(){if(!demo)throw new ResponseStatusException(HttpStatus.FORBIDDEN,"Synthetic scanner is disabled in enterprise mode");}
 public void checkSnapshot(Authentication auth,JsonNode payload){
  if(demo){if(!"SYNTHETIC".equals(payload.path("dataMode").asText()))deny();return;}
  if(auth==null||!auth.isAuthenticated())deny();
  var permitted=grants.getOrDefault(auth.getName(),Set.of());var required=new HashSet<String>();
  for(var r:payload.path("repos")){String name=r.path("name").asText("");if(name.isBlank())deny();required.add(name);}
  if(!permits(permitted,required))deny();
 }
 static boolean permits(Set<String> granted,Set<String> required){return !required.isEmpty()&&granted.containsAll(required);}
 private static void deny(){throw new ResponseStatusException(HttpStatus.FORBIDDEN,"Access denied");}
}
