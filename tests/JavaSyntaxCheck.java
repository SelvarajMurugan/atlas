import com.sun.source.util.JavacTask;
import javax.tools.*;
import java.nio.file.*;
import java.util.*;
class JavaSyntaxCheck {
 public static void main(String[] a)throws Exception{
  var paths=new ArrayList<Path>();for(String arg:a)try(var s=Files.walk(Path.of(arg))){s.filter(p->p.toString().endsWith(".java")).forEach(paths::add);}
  var compiler=ToolProvider.getSystemJavaCompiler();var d=new DiagnosticCollector<JavaFileObject>();try(var fm=compiler.getStandardFileManager(d,null,null)){
   var files=fm.getJavaFileObjectsFromPaths(paths);var task=(JavacTask)compiler.getTask(null,fm,d,List.of("-proc:none"),null,files);task.parse();
   var errors=d.getDiagnostics().stream().filter(x->x.getKind()==Diagnostic.Kind.ERROR).toList();if(!errors.isEmpty()){errors.forEach(System.err::println);System.exit(1);}System.out.println("PASS: Java syntax parse of "+paths.size()+" source/test files (not dependency compilation)");
  }
 }
}
