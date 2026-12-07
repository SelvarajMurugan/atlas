// Isolated headless browser. Only the local sample server is reachable from the test page.
const {chromium}=require('playwright-core')
const assert=require('node:assert/strict')
const base='http://127.0.0.1:8766'
async function main(){
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH,headless:true,chromiumSandbox:true})
 try{
  for(const width of [1440,390]){
   const page=await browser.newPage({viewport:{width,height:950},reducedMotion:'no-preference'})
   const errors=[]
   page.on('pageerror',e=>errors.push(e.message))
   await page.route('**/*',route=>new URL(route.request().url()).origin===base?route.continue():route.abort())
   page.setDefaultTimeout(8000); await page.goto(base+'/workspace')
   await page.getByRole('button',{name:'Explain',exact:true}).waitFor({timeout:12000})
   await page.getByRole('button',{name:/View stages/}).click()
   assert.equal(await page.locator('#phases article:visible').count(),5)
   await page.getByRole('searchbox').fill('invoice')
   await page.getByText(/matches/).first().waitFor()
   assert.ok(await page.locator('select').nth(2).locator('option').count()<10)
   await page.getByRole('searchbox').fill('')
   await page.getByRole('combobox',{name:/Explanation/}).selectOption('ko')
   await page.getByRole('button',{name:'Explain',exact:true}).click()
   await page.getByText(/발견된/).waitFor({timeout:10000})
   await page.getByRole('button',{name:'Next',exact:true}).click()
   await page.getByText(/Step 2 of/).waitFor()
   await page.getByLabel('Reduce motion').check()
   assert.equal(await page.getByRole('button',{name:'Play',exact:true}).isDisabled(),true)
   const size=await page.locator('body').evaluate(el=>el.scrollWidth)
   console.log(width,'viewport width, document width',size)
   await page.screenshot({path:'../../atlas-workspace-'+width+'.png',fullPage:true})
   assert.ok(size<=width+1)
   assert.deepEqual(errors,[])
   await page.close()
  }
  console.log('PASS desktop and mobile, bilingual explanation, stepping and reduced motion')
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
