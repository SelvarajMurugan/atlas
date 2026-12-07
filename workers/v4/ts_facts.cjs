// Syntax-only React/Redux metadata; never execute user sources.
const fs=require('node:fs');const ts=require('typescript');const src=fs.readFileSync(0,'utf8');const sf=ts.createSourceFile('fixture'+(process.argv[2]||'.tsx'),src,ts.ScriptTarget.Latest,true);if(sf.parseDiagnostics.length)throw Error('TS syntax error');
const out={routes:[],navigation:[],redux:[],apiCalls:[]};const line=n=>sf.getLineAndCharacterOfPosition(n.getStart(sf)).line+1;
function fnName(n){for(let x=n;x;x=x.parent){if(ts.isFunctionDeclaration(x)&&x.name)return x.name.text;if(ts.isVariableDeclaration(x)&&ts.isIdentifier(x.name))return x.name.text;}return null;}
function visit(n){
 if((ts.isJsxSelfClosingElement(n)||ts.isJsxOpeningElement(n))&&n.tagName.getText(sf)==='Route'){
  const attr=k=>n.attributes.properties.find(a=>ts.isJsxAttribute(a)&&a.name.getText(sf)===k)?.initializer;
  let p=attr('path'),e=attr('element');let path=p&&ts.isStringLiteral(p)?p.text:null;let component=e&&ts.isJsxExpression(e)&&e.expression&&ts.isJsxSelfClosingElement(e.expression)?e.expression.tagName.getText(sf):null;
  out.routes.push({path,component,line:line(n),status:path&&component?'SOURCE_DECLARED':'UNRESOLVED'});
 }
 if(ts.isCallExpression(n)){
  const f=n.expression,a=n.arguments[0],name=ts.isIdentifier(f)?f.text:ts.isPropertyAccessExpression(f)?f.name.text:null;
  if(name==='navigate'||name==='push'&&ts.isPropertyAccessExpression(f)&&f.expression.getText(sf)==='history')out.navigation.push({path:a&&ts.isStringLiteral(a)?a.text:null,handler:fnName(n),line:line(n)});
  if(name==='dispatch'||name==='createAsyncThunk')out.redux.push({kind:name,action:a&&ts.isStringLiteral(a)?a.text:a&&ts.isCallExpression(a)?a.expression.getText(sf):null,handler:fnName(n),line:line(n)});
  if(ts.isPropertyAccessExpression(f)&&f.expression.getText(sf)==='api'&&['get','post','put','patch','delete'].includes(name))out.apiCalls.push({verb:name.toUpperCase(),path:a&&ts.isStringLiteral(a)?a.text:null,handler:fnName(n),line:line(n)});
 }
 ts.forEachChild(n,visit);
}visit(sf);process.stdout.write(JSON.stringify(out));
