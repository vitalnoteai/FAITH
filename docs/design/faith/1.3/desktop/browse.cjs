const fs=require('fs'),cr=require(require('fs').existsSync('../../.runtime/node_modules/@sparticuz/chromium')?'../../.runtime/node_modules/@sparticuz/chromium':'@sparticuz/chromium'),pl=require('playwright'),{pathToFileURL}=require('url')
module.exports=async fn=>{const b=await pl.chromium.launch({executablePath:await cr.executablePath(),args:cr.args,headless:true});try{
 const p=await b.newPage({viewport:{width:1600,height:1000}})
 p.on('pageerror',e=>{console.error('App error',e.message,e.stack?.slice(0,600));process.exitCode=1})
 await p.goto(pathToFileURL(process.cwd()+'/FAITH-Desktop.html').href); await p.evaluate(()=>document.fonts.ready)
 await fn(p)
 }finally{await b.close()}}
