const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
const base='http://127.0.0.1:8766'
async function main(){
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,headless:true,chromiumSandbox:true})
 try{
  for(const width of [1440,390]){
   const p=await browser.newPage({viewport:{width,height:940}})
   p.setDefaultTimeout(7500)
   const errors=[],leaks=[]
   p.on('pageerror',e=>errors.push(e.message))
   await p.route('**/*',route=>{
    const req=route.request()
    if(JSON.stringify([req.url(),req.headers(),req.postData()]).includes('DUMMY-NEVER-SEND'))leaks.push('unsafe')
    return new URL(req.url()).origin===base?route.continue():route.abort()
   })
   await p.goto(base+'/workspace#journeys')
   await p.getByText('Guest · Sample data').waitFor()
   await p.getByText(/customer-web → orders-api → fulfilment-worker → billing-api/).waitFor()
   const guide=p.locator('#journeys')
   const orders=guide.locator('button.service').filter({hasText:'orders-api'})
   await orders.hover()
   await guide.getByText(/1 incoming · 1 outgoing/).waitFor()
   await guide.locator('button.connection').filter({hasText:'fulfilment-worker'}).click()
   await guide.getByText('POST /fulfil',{exact:true}).waitFor()
   await guide.getByText(/create_order · src/).first().waitFor()
   const dummy=p.locator('input[type=password]')
   await dummy.fill('DUMMY-NEVER-SEND')
   await guide.getByText(/Authorization: Bearer/).waitFor()
   await dummy.blur()
   assert.equal(await dummy.inputValue(),'')
   await guide.locator('button.connection').filter({hasText:'customer-web'}).click()
   await guide.getByText(/Illustrative 202/).waitFor()
   await guide.locator('.help').first().focus()
   assert.ok(await guide.locator('[role=tooltip]').first().isVisible())
   await guide.getByRole('link',{name:/Open sample Orders/}).click()
   await p.getByRole('button',{name:/Submit sample/}).click()
   await p.getByText(/SAMPLE-001/).waitFor()
   assert.deepEqual(errors,[])
   assert.deepEqual(leaks,[])
   console.log('PASS',width,'organization, UI journey, hover, both neighbors, method evidence, API preview, dummy token isolation, keyboard help, sample response')
   await p.close()
  }
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
