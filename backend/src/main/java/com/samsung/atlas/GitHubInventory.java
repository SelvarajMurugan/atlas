package com.samsung.atlas;
import com.fasterxml.jackson.databind.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import java.net.*;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.*;
import java.security.spec.PKCS8EncodedKeySpec;
import java.time.*;
import java.util.*;
@Service
public class GitHubInventory {
 private final boolean enabled;private final URI base;private final String org,app,installation,keyPath;private final ObjectMapper mapper;
 private final HttpClient http=HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).followRedirects(HttpClient.Redirect.NEVER).build();
 public GitHubInventory(ObjectMapper mapper,@Value("${atlas.github.enabled}")boolean enabled,@Value("${atlas.github.api-base}")String base,@Value("${atlas.github.organization}")String org,@Value("${atlas.github.app-id}")String app,@Value("${atlas.github.installation-id}")String installation,@Value("${atlas.github.private-key-file}")String keyPath){
  this.mapper=mapper;this.enabled=enabled;this.base=URI.create(base.replaceAll("/+$",""));this.org=org;this.app=app;this.installation=installation;this.keyPath=keyPath;
  if(enabled&&(!"https".equals(this.base.getScheme())||this.base.getHost()==null||this.base.getUserInfo()!=null||this.base.getQuery()!=null||this.base.getFragment()!=null||!org.matches("[A-Za-z0-9-]{1,100}")||!app.matches("[0-9]+")||!installation.matches("[0-9]+")||keyPath.isBlank()))throw new IllegalStateException("Invalid GitHub App configuration");
 }
 public boolean enabled(){return enabled;}
 public List<Map<String,Object>> discover(){if(!enabled)throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE,"GitHub integration is disabled");
  try{
   String jwt=appJwt();var tokenReply=request("POST","/app/installations/"+installation+"/access_tokens",jwt,"{\"permissions\":{\"contents\":\"read\",\"metadata\":\"read\"}}");
   if(!"read".equals(tokenReply.path("permissions").path("contents").asText()))throw new IllegalStateException("Token contents permission is not read-only");
   String token=tokenReply.path("token").asText();if(token.isBlank())throw new IllegalStateException("No installation token");
   var result=new LinkedHashMap<String,Map<String,Object>>();long total=-1;boolean done=false;
   for(int page=1;page<=500;page++){
    var response=request("GET","/installation/repositories?per_page=100&page="+page,token,null);var repos=response.path("repositories");if(!repos.isArray()||!response.path("total_count").canConvertToLong())throw new IllegalStateException("Incomplete inventory response");
    long count=response.path("total_count").asLong();if(total<0)total=count;else if(total!=count)throw new IllegalStateException("Inventory changed during pagination");
    for(var repo:repos){String id=repo.path("id").asText(),owner=repo.path("owner").path("login").asText();if(!org.equalsIgnoreCase(owner)||id.isBlank())throw new IllegalStateException("Unexpected installation owner");
     result.put(id,Map.of("id",id,"name",repo.path("name").asText(),"fullName",repo.path("full_name").asText(),"defaultBranch",repo.path("default_branch").asText(),"archived",repo.path("archived").asBoolean(),"language",repo.path("language").asText("unknown")));}
    if(result.size()==total){done=true;break;}if(repos.size()<100)break;
   }
   if(!done)throw new IllegalStateException("Inventory incomplete");return new ArrayList<>(result.values());
  }catch(Exception e){throw new ResponseStatusException(HttpStatus.BAD_GATEWAY,"GitHub inventory failed; check installation, network and permissions");}
 }
 private JsonNode request(String method,String path,String token,String body)throws Exception{
  URI uri=URI.create(base.toString()+path);var req=HttpRequest.newBuilder(uri).timeout(Duration.ofSeconds(30)).header("Authorization","Bearer "+token).header("Accept","application/vnd.github+json").header("X-GitHub-Api-Version","2022-11-28");
  if(method.equals("POST"))req.header("Content-Type","application/json").POST(HttpRequest.BodyPublishers.ofString(body));else req.GET();
  var response=http.send(req.build(),HttpResponse.BodyHandlers.ofInputStream());try(var in=response.body()){if(response.statusCode()<200||response.statusCode()>=300)throw new IllegalStateException("GitHub request failed");byte[] bytes=in.readNBytes(4_000_001);if(bytes.length>4_000_000)throw new IllegalStateException("GitHub response exceeded cap");return mapper.readTree(bytes);}
 }
 private String appJwt()throws Exception{
  String pem=Files.readString(Path.of(keyPath));if(!pem.contains("-----BEGIN PRIVATE KEY-----"))throw new IllegalStateException("Use a PKCS#8 private key");
  var raw=Base64.getMimeDecoder().decode(pem.replace("-----BEGIN PRIVATE KEY-----","").replace("-----END PRIVATE KEY-----",""));PrivateKey key=KeyFactory.getInstance("RSA").generatePrivate(new PKCS8EncodedKeySpec(raw));Arrays.fill(raw,(byte)0);
  long now=Instant.now().getEpochSecond();String h=b64("{\"alg\":\"RS256\",\"typ\":\"JWT\"}".getBytes(StandardCharsets.UTF_8));String p=b64(mapper.writeValueAsBytes(Map.of("iat",now-60,"exp",now+540,"iss",app)));String message=h+"."+p;
  var sig=Signature.getInstance("SHA256withRSA");sig.initSign(key);sig.update(message.getBytes(StandardCharsets.US_ASCII));return message+"."+b64(sig.sign());
 }
 private static String b64(byte[] x){return Base64.getUrlEncoder().withoutPadding().encodeToString(x);}
}
