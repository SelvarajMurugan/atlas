import com.sun.source.tree.*;
import com.sun.source.util.*;
import javax.tools.*;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** Parse-only supplemental catalogue. Never loads or executes analyzed classes. */
public class JavaFacts {
 static Map<String,Object> map(Object... kv){var m=new LinkedHashMap<String,Object>();for(int i=0;i<kv.length;i+=2)m.put((String)kv[i],kv[i+1]);return m;}
 static String ann(AnnotationTree a){String s=a.getAnnotationType().toString();return s.substring(s.lastIndexOf('.')+1);}
 static String literal(AnnotationTree a){for(var arg:a.getArguments()){ExpressionTree x=arg;if(x instanceof AssignmentTree as){if(!List.of("value","path","urlPatterns").contains(as.getVariable().toString()))continue;x=as.getExpression();}if(x instanceof LiteralTree l&&l.getValue() instanceof String s)return s;}return null;}
 static String argType(ExpressionTree e){if(e instanceof LiteralTree l){Object v=l.getValue();if(v instanceof String)return "String";if(v instanceof Integer)return "int";if(v instanceof Long)return "long";if(v instanceof Boolean)return "boolean";if(v instanceof Double)return "double";}return null;}
 public static void main(String[] args)throws Exception{
  String source=new String(System.in.readAllBytes(),StandardCharsets.UTF_8);if(source.length()>600000)throw new IllegalArgumentException("Source too large");
  var compiler=ToolProvider.getSystemJavaCompiler();var diagnostics=new DiagnosticCollector<JavaFileObject>();
  var input=new SimpleJavaFileObject(URI.create("string:///Fixture.java"),JavaFileObject.Kind.SOURCE){public CharSequence getCharContent(boolean ignore){return source;}};
  try(var manager=compiler.getStandardFileManager(diagnostics,null,StandardCharsets.UTF_8)){
   var task=(JavacTask)compiler.getTask(null,manager,diagnostics,List.of("-proc:none"),null,List.of(input));var unit=task.parse().iterator().next();var positions=Trees.instance(task).getSourcePositions();
   var classes=new ArrayList<Object>();String pkg=unit.getPackageName()==null?"":unit.getPackageName().toString();
   for(var decl:unit.getTypeDecls())if(decl instanceof ClassTree cls){
    var fields=new ArrayList<Object>();var methods=new ArrayList<Object>();String cname=cls.getSimpleName().toString();
    String servlet=null;for(var a:cls.getModifiers().getAnnotations())if(ann(a).equals("WebServlet"))servlet=literal(a);
    for(var member:cls.getMembers()){
     if(member instanceof VariableTree v && !v.getModifiers().getFlags().contains(javax.lang.model.element.Modifier.STATIC))fields.add(map("name",v.getName().toString(),"type",v.getType().toString()));
     if(!(member instanceof MethodTree m)||m.getName().contentEquals("<init>"))continue;
     var params=new ArrayList<Object>();for(var p:m.getParameters())params.add(map("name",p.getName().toString(),"type",p.getType().toString(),"annotations",p.getModifiers().getAnnotations().stream().map(JavaFacts::ann).toList()));
     var calls=new ArrayList<Object>();var constructors=new ArrayList<Object>();
     if(m.getBody()!=null)new TreeScanner<Void,Void>(){
      @Override public Void visitMethodInvocation(MethodInvocationTree c,Void unused){String rec=null,n=null;if(c.getMethodSelect() instanceof MemberSelectTree s){if(s.getExpression() instanceof IdentifierTree r)rec=r.getName().toString();else if(s.getExpression() instanceof MemberSelectTree t&&t.getExpression().toString().equals("this"))rec=t.getIdentifier().toString();n=s.getIdentifier().toString();}else if(c.getMethodSelect() instanceof IdentifierTree i)n=i.getName().toString();if(n!=null){var types=new ArrayList<Object>();for(var a:c.getArguments())types.add(argType(a));calls.add(map("receiver",rec,"name",n,"argTypes",types,"line",unit.getLineMap().getLineNumber(positions.getStartPosition(unit,c))));}return super.visitMethodInvocation(c,unused);}
      @Override public Void visitNewClass(NewClassTree c,Void unused){var inputs=new ArrayList<Object>();for(var a:c.getArguments()){
       if(a instanceof MethodInvocationTree call&&call.getArguments().isEmpty()&&call.getMethodSelect() instanceof MemberSelectTree sel&&sel.getExpression() instanceof IdentifierTree r)inputs.add(map("kind","FIELD_CANDIDATE","receiver",r.getName().toString(),"field",sel.getIdentifier().toString()));
       else if(a instanceof MemberSelectTree sel&&sel.getExpression() instanceof IdentifierTree r)inputs.add(map("kind","FIELD_CANDIDATE","receiver",r.getName().toString(),"field",sel.getIdentifier().toString()));
       else if(a instanceof LiteralTree)inputs.add(map("kind","LITERAL","type",argType(a)));else inputs.add(map("kind","UNKNOWN"));}
       constructors.add(map("target",c.getIdentifier().toString(),"inputs",inputs,"line",unit.getLineMap().getLineNumber(positions.getStartPosition(unit,c))));return super.visitNewClass(c,unused);}
     }.scan(m.getBody(),null);
     methods.add(map("name",m.getName().toString(),"parameters",params,"returnType",m.getReturnType().toString(),"line",unit.getLineMap().getLineNumber(positions.getStartPosition(unit,m)),"endLine",unit.getLineMap().getLineNumber(positions.getEndPosition(unit,m)-1),"calls",calls,"constructors",constructors));
    }
    classes.add(map("name",cname,"qualifiedName",pkg.isEmpty()?cname:pkg+"."+cname,"kind",cls.getKind().name(),"implements",cls.getImplementsClause().stream().map(Object::toString).toList(),"fields",fields,"methods",methods,"servlet",servlet,"line",unit.getLineMap().getLineNumber(positions.getStartPosition(unit,cls))));
   }
   if(diagnostics.getDiagnostics().stream().anyMatch(d->d.getKind()==Diagnostic.Kind.ERROR))throw new IllegalArgumentException("Java syntax error");
   System.out.println(JavaAst.json(classes));
  }
 }
}
