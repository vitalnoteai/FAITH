const fs=require('fs'),cp=require('child_process'),read=f=>fs.readFileSync(f,'utf8'),b64=f=>fs.readFileSync(f).toString('base64')
for(let cwd of ['desktop','clinician'])cp.execFileSync(process.execPath,['build.cjs'],{cwd})
const fonts=fs.readdirSync('assets/fonts').filter(v=>v.endsWith('.ttf')).map(v=>'@font-face{font-family:'+v.split('_')[0]+';font-weight:'+(v.includes('Bold')?700:400)+';src:url(data:font/ttf;base64,'+b64('assets/fonts/'+v)+')}').join('')
let brand='data:image/svg+xml;base64,'+b64('assets/logo/FAITH-01-Horizontal.svg'),mark='data:image/svg+xml;base64,'+b64('assets/logo/FAITH-01-Symbol.svg')
for(let [audience,name,modules] of [['staff','Agency',['intake','needs','adapt','partners']],['patient','Patient-Family',['family']]]){
 const archives=audience==='staff'?{DESK:b64('desktop/FAITH-Desktop.html'),FIELD:b64('clinician/FAITH-Clinician.html')}:{}
 const css=fonts+read('style.css')+modules.map(k=>read(k+'.css')).join('\n')
 const js='const '+Object.entries({paths:JSON.parse(read('icons.json')),audience,brand,mark,archives}).map(([k,v])=>k+'='+JSON.stringify(v)).join(',')+';\n'+['common',...modules,'shell'].map(k=>read(k+'.js')).join('\n;\n')
 const out='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FAITH</title><style>'+css+'</style><body><div id="mainFrame"></div><div role="status" id="notice"></div><dialog id="modal" aria-labelledby="mt"></dialog><iframe id="archive" title="FAITH design workspace" hidden></iframe><script>'+js+'</script></body></html>'
 fs.writeFileSync('FAITH-'+name+'.html',out)
}
