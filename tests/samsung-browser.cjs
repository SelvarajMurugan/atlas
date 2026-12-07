const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
const base='http://127.0.0.1:8766'
async function main(){
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,headless:true,chromiumSandbox:true})
 try{
  for(const width of [1440,390]){
   const page=await browser.newPage({viewport:{width,height:970},reducedMotion:'no-preference'})
   page.setDefaultTimeout(10000)
   const errors=[],external=[]
   page.on('pageerror',e=>errors.push(e.message))
   await page.route('**/*',route=>{
    if(new URL(route.request().url()).origin===base)return route.continue()
    external.push(route.request().url());return route.abort()
   })
   await page.goto(base+'/workspace')
   await page.getByRole('link',{name:/Open sign-in journey/}).click()
   const button=name=>page.getByRole('button',{name,exact:typeof name==='string'})
   const state=name=>page.getByRole('heading',{name,exact:true}).waitFor()
   await button('Sign in').click()
   await state('Signed in')
   await button('Play').click()
   await button('Pause').click()
   await button('Next').click()
   await button('Reset').click()
   await page.getByLabel('Reduce motion').check()
   assert.ok(await button('Play').isDisabled())
   await page.locator('.service-map').getByText('Identity',{exact:true}).hover()
   await page.locator('pre').getByText(/account.requiresMfa/).first().waitFor({timeout:1000}).catch(async()=>assert.ok((await page.locator('pre').innerText()).includes('account.requiresMfa')))
   await button(/Invalid credentials/).click()
   await button('Sign in').click()
   await state('Invalid credentials')
   for(const [decision,expected] of [['Reject','MFA rejected'],['Expire','MFA expired'],['Approve sample MFA','Signed in']]){
     await button(/MFA challenge/).click()
     await button('Sign in').click()
     await state('MFA required')
     await button(decision).click()
     await state(expected)
   }
   await button('한국어').click()
   await page.getByText(/로그인이 완료/).waitFor()
   await button('English').click()
   await button(/Audit retry/).click()
   await button('Sign in').click()
   await state('Signed in')
   await page.getByText(/Retry the same event ID/).click()
   await page.getByText(/One audit record committed/).click()
   assert.equal(await page.locator('input[type=password]').count(),0)
   assert.deepEqual(await page.locator('.samsung .card.wide .line b').filter({hasText:/^POST /}).allTextContents(),['POST /api/auth/signin','POST /internal/authenticate','POST /internal/token'])
   assert.ok(await page.locator('body').evaluate(el=>el.scrollWidth)<=width+1)
   await page.evaluate(()=>window.scrollTo(0,0))
   await page.screenshot({path:'../../samsung-account-'+width+'.png',fullPage:true})
   assert.deepEqual(errors,[]);assert.deepEqual(external,[])
   console.log('PASS',width,'success / invalid / MFA approve, reject, expire / retry / evidence / Korean / reduced motion / no external requests')
   await page.close()
  }
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
