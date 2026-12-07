package com.samsung.atlas;
import com.fasterxml.jackson.databind.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;
import java.util.*;
@Repository
public class SnapshotStore {
 public record Published(UUID runId,JsonNode payload){}
 private final JdbcTemplate jdbc;private final ObjectMapper mapper;
 public SnapshotStore(JdbcTemplate jdbc,ObjectMapper mapper){this.jdbc=jdbc;this.mapper=mapper;}
 public void recover(){jdbc.update("UPDATE scan_jobs SET status='FAILED', failure_code='INTERRUPTED',completed_at=now() WHERE status IN ('RUNNING','QUEUED')");}
 public void create(UUID id){jdbc.update("INSERT INTO scan_jobs(id,status) VALUES (?,'QUEUED')",id);}
 public void start(UUID id){jdbc.update("UPDATE scan_jobs SET status='RUNNING',started_at=now() WHERE id=?",id);}
 public void fail(UUID id,String code){jdbc.update("UPDATE scan_jobs SET status='FAILED',failure_code=?,completed_at=now() WHERE id=? AND status<>'READY'",code,id);}
 @Transactional("atlasSqlTransactionManager") public void publish(UUID id,JsonNode payload){
  jdbc.update("INSERT INTO published_snapshots(run_id,snapshot_id,scanner_version,payload) VALUES (?,?,?,cast(? as jsonb))",id,payload.path("snapshotId").asText(),payload.path("scannerVersion").asText(),payload.toString());
  int updated=jdbc.update("UPDATE scan_jobs SET status='READY',snapshot_id=?,completed_at=now() WHERE id=? AND status='RUNNING'",payload.path("snapshotId").asText(),id);
  if(updated!=1)throw new IllegalStateException("Publication state conflict");
 }
 public Optional<Published> latest(){return jdbc.query("SELECT run_id,payload::text FROM published_snapshots ORDER BY published_at DESC,run_id DESC LIMIT 1",(rs,i)->new Published(rs.getObject(1,UUID.class),parse(rs.getString(2)))).stream().findFirst();}
 public Published byRun(UUID id){return jdbc.query("SELECT run_id,payload::text FROM published_snapshots WHERE run_id=?",(rs,i)->new Published(rs.getObject(1,UUID.class),parse(rs.getString(2))),id).stream().findFirst().orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND,"Snapshot not found"));}
 public Map<String,Object> job(UUID id){return jdbc.queryForList("SELECT id,status,snapshot_id,created_at,started_at,completed_at,failure_code FROM scan_jobs WHERE id=?",id).stream().findFirst().orElseThrow(()->new ResponseStatusException(HttpStatus.NOT_FOUND,"Scan not found"));}
 public void audit(String actor,String action,String outcome){jdbc.update("INSERT INTO audit_events(actor,action,outcome) VALUES (?,?,?)",actor,action,outcome);}
 private JsonNode parse(String s){try{return mapper.readTree(s);}catch(Exception e){throw new IllegalStateException("Invalid snapshot payload",e);}}
}
