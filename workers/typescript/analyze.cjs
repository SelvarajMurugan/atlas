// Parse only; never import, transpile, evaluate or execute repository sources.
const fs=require('node:fs');const ts=require('typescript');
const src=fs.readFileSync(0,'utf8');if(src.length>600000)throw Error('source too large');
const ext=process.argv[2]||'.tsx';const sf=ts.createSourceFile('fixture'+ext,src,ts.ScriptTarget.Latest,true);
if(sf.parseDiagnostics.length)throw Error('TypeScript syntax error');
const out={methods:[],buttons:[],fields:{},class:'UI',client:null,table:null,entity:null,listener:null,repositoryEntity:null};
out.typedMethods=[];
function visit(n){
 if(ts.isClassDeclaration(n)&&n.name){
  for(const member of n.members){
   if(ts.isMethodDeclaration(member)&&member.body&&ts.isIdentifier(member.name)){
    out.typedMethods.push({label:n.name.text+'.'+member.name.text,start:member.getStart(sf)});
   }
  }
 }
 if(ts.isFunctionDeclaration(n)&&n.name&&n.body){
  const receiverTypes=new Map();
  for(const arg of n.parameters){
   if(ts.isIdentifier(arg.name)&&arg.type&&ts.isTypeReferenceNode(arg.type)&&ts.isIdentifier(arg.type.typeName)){
    receiverTypes.set(arg.name.text,arg.type.typeName.text);
   }
  }
  const calls=[];function inner(x){if(ts.isCallExpression(x)){const fn=x.expression;const a=x.arguments[0];if(ts.isIdentifier(fn))calls.push({receiver:null,name:fn.text,offset:x.getStart(sf),argument:null});else if(ts.isPropertyAccessExpression(fn)&&ts.isIdentifier(fn.expression))calls.push({receiver:fn.expression.text,receiverType:receiverTypes.get(fn.expression.text),name:fn.name.text,offset:x.getStart(sf),argument:a&&ts.isStringLiteral(a)?a.text:null});}ts.forEachChild(x,inner);}inner(n.body);
  if(out.methods.some(m=>m.name===n.name.text))throw Error('Overloads unsupported in transitional resolver');
  out.methods.push({name:n.name.text,start:n.getStart(sf),end:n.end-1,bodyStart:n.body.getStart(sf)+1,bodyEnd:n.body.end-1,route:null,verb:null,listener:null,calls,guards:[]});
 }
 if(ts.isJsxElement(n)&&n.openingElement.tagName.getText(sf)==='button'){
  const attr=n.openingElement.attributes.properties.find(x=>ts.isJsxAttribute(x)&&x.name.getText(sf)==='onClick');
  if(attr?.initializer&&ts.isJsxExpression(attr.initializer)&&attr.initializer.expression&&ts.isIdentifier(attr.initializer.expression)){
   const label=n.children.filter(ts.isJsxText).map(x=>x.getText(sf)).join('').trim();if(label)out.buttons.push({handler:attr.initializer.expression.text,label,start:n.getStart(sf),end:n.end-1});
  }
 }
 ts.forEachChild(n,visit);
}visit(sf);process.stdout.write(JSON.stringify(out));
