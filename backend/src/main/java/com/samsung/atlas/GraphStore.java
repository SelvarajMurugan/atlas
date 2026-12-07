package com.samsung.atlas;
import com.fasterxml.jackson.databind.JsonNode;
import org.neo4j.driver.*;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Repository;
import java.util.*;
@Repository
public class GraphStore {
 private final Driver driver;private final String db;
 public GraphStore(Driver driver,@Value("${atlas.neo4j-database}")String db){this.driver=driver;this.db=db;}
 private Session session(){return driver.session(SessionConfig.forDatabase(db));}
 public void stage(UUID run,JsonNode payload){
  List<Map<String,Object>> nodes=new ArrayList<>(),edges=new ArrayList<>();
  for(var n:payload.path("nodes"))nodes.add(Map.of("id",n.path("id").asText(),"label",n.path("label").asText(),"kind",n.path("type").asText(),"repo",n.path("repo").asText()));
  for(var e:payload.path("edges"))edges.add(Map.of("id",e.path("id").asText(),"source",e.path("source").asText(),"target",e.path("target").asText(),"kind",e.path("type").asText(),"resolution",e.path("resolution").asText()));
  try(var s=session()){
   s.run("CREATE CONSTRAINT atlas_node_key IF NOT EXISTS FOR (n:AtlasNode) REQUIRE (n.runId,n.id) IS UNIQUE").consume();
   s.run("CREATE CONSTRAINT atlas_run_key IF NOT EXISTS FOR (r:AtlasRun) REQUIRE r.id IS UNIQUE").consume();
   s.executeWrite(tx->{
    String id=run.toString();tx.run("CREATE (r:AtlasRun {id:$run, fingerprint:$fingerprint})",Map.of("run",id,"fingerprint",payload.path("snapshotId").asText())).consume();
    tx.run("UNWIND $nodes AS n CREATE (v:AtlasNode {runId:$run,id:n.id,label:n.label,kind:n.kind,repo:n.repo})",Map.of("run",id,"nodes",nodes)).consume();
    long count=tx.run("UNWIND $edges AS e MATCH (a:AtlasNode {runId:$run,id:e.source}), (b:AtlasNode {runId:$run,id:e.target}) CREATE (a)-[r:ATLAS_EDGE {id:e.id,kind:e.kind,resolution:e.resolution}]->(b) RETURN count(r) AS n",Map.of("run",id,"edges",edges)).single().get("n").asLong();
    if(count!=edges.size())throw new IllegalStateException("Graph edge count mismatch");return null;
   });
  }
 }
 public List<Map<String,Object>> neighbors(UUID run,String nodeId){try(var s=session()){
  return s.executeRead(tx->tx.run("MATCH (a:AtlasNode {runId:$run,id:$id})-[r:ATLAS_EDGE]-(b:AtlasNode {runId:$run}) RETURN DISTINCT b.id AS id,b.label AS label,b.kind AS type,r.kind AS relation ORDER BY label LIMIT 100",Map.of("run",run.toString(),"id",nodeId)).list(rec->rec.asMap()));
 }}
}
