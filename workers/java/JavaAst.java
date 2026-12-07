import com.sun.source.tree.*;
import com.sun.source.util.*;
import javax.tools.*;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** Parse only; no analyze(), generate(), annotation processing or application class loading. */
public class JavaAst {
    static Map<String,Object> map(Object... args) { var m=new LinkedHashMap<String,Object>(); for(int i=0;i<args.length;i+=2)m.put((String)args[i],args[i+1]);return m; }
    static String json(Object v) {
        if(v==null)return "null"; if(v instanceof Number || v instanceof Boolean)return v.toString();
        if(v instanceof Map<?,?> m){var j=new StringJoiner(",","{","}");m.forEach((k,x)->j.add(json(k.toString())+":"+json(x)));return j.toString();}
        if(v instanceof Iterable<?> a){var j=new StringJoiner(",","[","]");for(var x:a)j.add(json(x));return j.toString();}
        var s=v.toString(); var b=new StringBuilder("\"");for(char c:s.toCharArray()){switch(c){case '\\'->b.append("\\\\");case '"'->b.append("\\\"");case '\n'->b.append("\\n");case '\r'->b.append("\\r");case '\t'->b.append("\\t");default->{if(c<32)b.append(String.format("\\u%04x",(int)c));else b.append(c);}}}return b.append('"').toString();
    }
    static String name(AnnotationTree a){String n=a.getAnnotationType().toString();return n.substring(n.lastIndexOf('.')+1);}
    static String argument(AnnotationTree a,String... keys){for(var e:a.getArguments()){
        ExpressionTree value=e; String key="value"; if(e instanceof AssignmentTree as){key=as.getVariable().toString();value=as.getExpression();}
        if(Arrays.asList(keys).contains(key)&&value instanceof LiteralTree l&&l.getValue() instanceof String s)return s;
    }return null;}
    static boolean classRouteEqualsEmpty(String s){return "".equals(s);}
    static String joinRoute(String prefix,String route){if(prefix==null||route==null)return null;return ("/"+prefix+"/"+route).replaceAll("/+","/").replaceAll("(?<=.)/$","");}
    static String simpleType(Tree t){ if(t==null)return "";if(t instanceof ParameterizedTypeTree p)t=p.getType();String x=t.toString();return x.substring(x.lastIndexOf('.')+1); }
    public static void main(String[] args) throws Exception {
        String src=new String(System.in.readAllBytes(),StandardCharsets.UTF_8);if(src.length()>600000)throw new IllegalArgumentException("source too large");
        var compiler=ToolProvider.getSystemJavaCompiler(); var diagnostics=new DiagnosticCollector<JavaFileObject>();
        var input=new SimpleJavaFileObject(URI.create("string:///Fixture.java"),JavaFileObject.Kind.SOURCE){ public CharSequence getCharContent(boolean ignore){return src;}};
        try(var manager=compiler.getStandardFileManager(diagnostics,null,StandardCharsets.UTF_8)){
            var task=(JavacTask)compiler.getTask(null,manager,diagnostics,List.of("-proc:none"),null,List.of(input));
            var units=task.parse();var unit=units.iterator().next();var pos=Trees.instance(task).getSourcePositions();
            var methods=new ArrayList<Object>();var fields=new LinkedHashMap<String,String>();
            var out=map("methods",methods,"buttons",List.of(),"fields",fields,"class","","client",null,"table",null,"entity",null,"listener",null,"repositoryEntity",null,"tableOffset",0);
            var classes=unit.getTypeDecls().stream().filter(x->x instanceof ClassTree).map(x->(ClassTree)x).toList();
            if(classes.size()>1)throw new IllegalArgumentException("Multiple top-level classes unsupported in transitional resolver");
            if(!classes.isEmpty()){
                var cls=classes.get(0);out.put("class",cls.getSimpleName().toString());
                String classRoute="";
                for(var a:cls.getModifiers().getAnnotations()) {if(name(a).equals("RequestMapping"))classRoute=argument(a,"value","path");if(name(a).equals("FeignClient"))out.put("client",argument(a,"name","value"));if(name(a).equals("Table")){out.put("table",argument(a,"name"));out.put("tableOffset",pos.getStartPosition(unit,a));}}
                for(var t:cls.getImplementsClause())if(t instanceof ParameterizedTypeTree p && simpleType(p).equals("JpaRepository"))out.put("repositoryEntity",simpleType(p.getTypeArguments().get(0)));
                if(cls.getExtendsClause() instanceof ParameterizedTypeTree p && simpleType(p).equals("JpaRepository"))out.put("repositoryEntity",simpleType(p.getTypeArguments().get(0)));
                var names=new HashSet<String>();
                for(var member:cls.getMembers()){
                    if(member instanceof VariableTree v)fields.put(v.getName().toString(),simpleType(v.getType()));
                    if(!(member instanceof MethodTree m) || m.getName().contentEquals("<init>"))continue;
                    if(!names.add(m.getName().toString()))throw new IllegalArgumentException("Overloaded methods require signature-aware resolver");
                    long start=pos.getStartPosition(unit,m),end=pos.getEndPosition(unit,m);String route=null,verb=null,listener=null;long annotationStart=start;
                    for(var a:m.getModifiers().getAnnotations()){
                        String an=name(a);if(List.of("GetMapping","PostMapping","PutMapping","DeleteMapping","PatchMapping").contains(an)){route=argument(a,"value","path");verb=an.replace("Mapping","").toUpperCase(Locale.ROOT);annotationStart=pos.getStartPosition(unit,a);}
                        if(an.equals("KafkaListener")){listener=argument(a,"topics");annotationStart=pos.getStartPosition(unit,a);}
                    }
                    if(route!=null && !classRouteEqualsEmpty(classRoute))route=joinRoute(classRoute,route);
                    long bs=m.getBody()==null?end:pos.getStartPosition(unit,m.getBody())+1,be=m.getBody()==null?end:pos.getEndPosition(unit,m.getBody())-1;
                    var calls=new ArrayList<Object>();var guards=new ArrayList<Object>();
                    if(m.getBody()!=null)new TreeScanner<Void,Void>(){
                        @Override public Void visitMethodInvocation(MethodInvocationTree call,Void unused){
                            if(call.getMethodSelect() instanceof MemberSelectTree sel && sel.getExpression() instanceof IdentifierTree rec){
                                long a=pos.getStartPosition(unit,call);Object arg=null;if(!call.getArguments().isEmpty()&&call.getArguments().get(0) instanceof LiteralTree lit)arg=lit.getValue();
                                calls.add(map("receiver",rec.getName().toString(),"name",sel.getIdentifier().toString(),"offset",a,"argument",arg));}
                            return super.visitMethodInvocation(call,unused);
                        }
                        @Override public Void visitIf(IfTree it,Void unused){var cond=it.getCondition();while(cond instanceof ParenthesizedTree p)cond=p.getExpression();
                            long a=pos.getStartPosition(unit,it),b=pos.getEndPosition(unit,it.getThenStatement())-1;long cs=pos.getStartPosition(unit,cond),ce=pos.getEndPosition(unit,cond);
                            boolean early=it.getThenStatement() instanceof ReturnTree || (it.getThenStatement() instanceof BlockTree block && !block.getStatements().isEmpty() && block.getStatements().get(block.getStatements().size()-1) instanceof ReturnTree);
                            guards.add(map("condition",src.substring((int)cs,(int)ce).trim(),"start",a,"end",b,"earlyReturn",early));
                            return super.visitIf(it,unused);}
                    }.scan(m.getBody(),null);
                    methods.add(map("name",m.getName().toString(),"start",start,"end",end-1,"bodyStart",bs,"bodyEnd",be,"route",route,"verb",verb,"listener",listener,"annotationStart",annotationStart,"calls",calls,"guards",guards));
                }
            }
            if(diagnostics.getDiagnostics().stream().anyMatch(d->d.getKind()==Diagnostic.Kind.ERROR))throw new IllegalArgumentException("Java syntax error");
            System.out.println(json(out));
        }
    }
}
