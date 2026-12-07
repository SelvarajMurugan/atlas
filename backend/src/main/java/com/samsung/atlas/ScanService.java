package com.samsung.atlas;
import com.fasterxml.jackson.databind.*;
import jakarta.annotation.*;
import org.slf4j.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.http.HttpStatus;
import java.nio.file.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;
@Service
public class ScanService {
 private static final Logger log=LoggerFactory.getLogger(ScanService.class);
 private final SnapshotStore store;private final GraphStore graph;private final ObjectMapper mapper;private final Path root,state;private final AccessPolicy access;
 private final ExecutorService queue=Executors.newSingleThreadExecutor();private final AtomicBoolean busy=new AtomicBoolean();
 public ScanService(SnapshotStore store,GraphStore graph,ObjectMapper mapper,AccessPolicy access,@Value("${atlas.root}")String root,@Value("${atlas.state-dir}")String state){this.store=store;this.graph=graph;this.mapper=mapper;this.access=access;this.root=Path.of(root).toAbsolutePath().normalize();this.state=Path.of(state).toAbsolutePath().normalize();}
 @PostConstruct void init(){if(access.demo())store.recover();}
 @PreDestroy void shutdown(){queue.shutdownNow();}
 public UUID submit(){access.syntheticScanOnly();if(!busy.compareAndSet(false,true))throw new ResponseStatusException(HttpStatus.CONFLICT,"Scan already active");UUID id=UUID.randomUUID();try{store.create(id);queue.submit(()->run(id));return id;}catch(RuntimeException e){busy.set(false);throw e;}}
 private void run(UUID id){Path work=null;Process process=null;try{
  store.start(id);Files.createDirectories(state);work=Files.createTempDirectory(state,"scan-");Path output=work.resolve("output.json"),previous=work.resolve("previous.json");
  var old=store.latest();if(old.isPresent())Files.writeString(previous,old.get().payload().toString());
  var builder=new ProcessBuilder("python3",root.resolve("workers/atlas_resolver.py").toString(),"--v4","--cache",state.resolve("parse-cache.json").toString(),"--previous",previous.toString(),"--output",output.toString());
  var env=builder.environment();env.keySet().removeIf(k->!Set.of("PATH","NODE_PATH","LANG","LC_ALL","JAVA_HOME","SYSTEMROOT").contains(k));
  builder.directory(root.toFile());builder.redirectError(work.resolve("worker.err").toFile());builder.redirectOutput(work.resolve("worker.out").toFile());process=builder.start();
  if(!process.waitFor(180,TimeUnit.SECONDS)){process.destroyForcibly();throw new IllegalStateException("Worker timeout");}
  if(process.exitValue()!=0||!Files.isRegularFile(output)||Files.size(output)>20_000_000)throw new IllegalStateException("Worker failed or exceeded output limit");
  JsonNode payload=mapper.readTree(output.toFile());validate(payload);graph.stage(id,payload);store.publish(id,payload);log.info("Published synthetic scan {}",id);
 }catch(Exception e){log.warn("Scan {} failed: {}",id,e.getClass().getSimpleName());try{store.fail(id,"SCAN_FAILED");}catch(Exception ignored){log.error("Failed to persist scan status");}}
 finally{if(process!=null&&process.isAlive()){process.descendants().forEach(ProcessHandle::destroyForcibly);process.destroyForcibly();}if(work!=null)try(var paths=Files.walk(work)){paths.sorted(Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception ignored){}});}catch(Exception ignored){}busy.set(false);}}
 static void validate(JsonNode p){
  if(!"SYNTHETIC".equals(p.path("dataMode").asText())||!p.path("snapshotId").asText().matches("[a-f0-9]{24}")||!p.path("repos").isArray()||p.path("repos").isEmpty()||!p.path("nodes").isArray()||!p.path("edges").isArray()||!p.path("sources").isObject())throw new IllegalArgumentException("Invalid synthetic snapshot contract");
  Set<String> ids=new HashSet<>(),edges=new HashSet<>();for(var n:p.path("nodes")){if(n.path("id").asText().isBlank()||!ids.add(n.path("id").asText())||!validEvidence(n,p))throw new IllegalArgumentException("Invalid node");}
  for(var e:p.path("edges")){if(!ids.contains(e.path("source").asText())||!ids.contains(e.path("target").asText())||!edges.add(e.path("id").asText())||!validEvidence(e,p))throw new IllegalArgumentException("Invalid edge");}
  for(var variant:p.path("variants"))for(var step:variant.path("steps"))if(!ids.contains(step.path("nodeId").asText()))throw new IllegalArgumentException("Unknown journey node");
 }
 private static boolean validEvidence(JsonNode n,JsonNode p){var e=n.path("evidence");var src=p.path("sources").path(e.path("repo").asText()+"/"+e.path("path").asText());return src.isObject()&&e.path("sha256").asText().matches("[a-f0-9]{64}")&&e.path("sha256").asText().equals(src.path("sha256").asText())&&e.path("startLine").asInt()>0&&e.path("endLine").asInt()>=e.path("startLine").asInt();}
}
